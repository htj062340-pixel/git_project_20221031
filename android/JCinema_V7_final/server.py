from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from urllib.request import urlopen, Request
from urllib.parse import urlsplit, parse_qsl, urlencode, unquote
from urllib.error import HTTPError
from pathlib import Path
import os, json, re, webbrowser
import account
from threading import Timer, Lock
from time import monotonic
from collections import OrderedDict
CACHE=OrderedDict()
CACHE_LOCK=Lock()

ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)
for line in ((ROOT/'.env').read_text(encoding='utf-8') if (ROOT/'.env').exists() else '').splitlines():
    if '=' in line:
        k,v=line.split('=',1)
        os.environ.setdefault(k.strip(),v.strip())
class Handler(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
    def reply(self,status,data):
        self.send_response(status)
        self.send_header('Content-Type','application/json; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.end_headers()
        self.wfile.write(json.dumps(data,ensure_ascii=False).encode())
    def do_POST(self):
        if not account.serve(self,urlsplit(self.path).path,"POST"): self.send_error(404)
    def do_GET(self):
        u=urlsplit(self.path)
        if account.serve(self,u.path,"GET"): return
        params=dict(parse_qsl(u.query))
        routes={'/api/bus/station':'busstationservice/v2/getBusStationListv2','/api/bus/arrival':'busarrivalservice/v2/getBusArrivalListv2','/api/bus/nearby':'busstationservice/v2/getBusStationAroundListv2'}
        if u.path in routes:
            url='https://apis.data.go.kr/6410000/'+routes[u.path]
            params={k:v for k,v in params.items() if k in ('keyword','stationId','x','y')}
            params.update(serviceKey=os.environ.get('BUS_API_KEY',''),format='json')
        elif u.path == '/api/weather':
            try:
                lat,lon=float(params['lat']),float(params['lon'])
                if not (33<=lat<=39 and 124<=lon<=132): raise ValueError()
            except (KeyError,ValueError): return self.reply(400,{'error':'좌표 오류'})
            url='https://api.open-meteo.com/v1/forecast'
            params={'latitude':lat,'longitude':lon,'current':'temperature_2m,apparent_temperature,weather_code','daily':'temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code','timezone':'Asia/Seoul','forecast_days':3}
        elif re.fullmatch(r'/api/tmdb/(movie/(now_playing|upcoming|popular|top_rated|\d+)|search/movie)',u.path):
            url='https://api.themoviedb.org/3/'+u.path.removeprefix('/api/tmdb/')
            params={k:v for k,v in params.items() if k in ('language','region','page','append_to_response','query')}
            params['api_key']=os.environ.get('TMDB_API_KEY','')
        elif u.path in ('/','/index.html','/bus.html','/pro.js','/match.js','/match.css','/mobility.css','/tour.html') or u.path.startswith('/14rd/') and (ROOT/'14rd').resolve() in (ROOT/unquote(u.path).lstrip('/')).resolve().parents and not any(part.startswith('.') for part in unquote(u.path).split('/')[2:]):
            return super().do_GET()
        else:
            return self.send_error(404)
        cache_key=(u.path,tuple(sorted(params.items()))) if u.path.startswith('/api/tmdb/') or u.path=='/api/weather' else None
        if cache_key:
            with CACHE_LOCK:
                hit=CACHE.get(cache_key)
                if hit and monotonic()-hit[0]<600:
                    return self.reply(200,hit[1])
        try:
            with urlopen(Request(url+'?'+urlencode(params),headers={'Accept':'application/json'}),timeout=15) as r:
                data=json.loads(r.read(5000000))
                if cache_key:
                    with CACHE_LOCK:
                        CACHE[cache_key]=(monotonic(),data)
                        CACHE.move_to_end(cache_key)
                        while len(CACHE)>512: CACHE.popitem(last=False)
                self.reply(200,data)
        except HTTPError as e:
            self.reply(502,{'error':f'외부 API 오류 HTTP {e.code}. 인증키 및 서비스 승인 상태를 확인하세요.'})
        except Exception:
            self.reply(502,{'error':'외부 API 연결 실패. 인터넷 및 이용 승인 상태를 확인하세요.'})
    def list_directory(self,path): return self.send_error(403)
    def do_HEAD(self): return self.send_error(405)
if __name__=='__main__':
    hosted='PORT' in os.environ
    port=int(os.environ.get('PORT','8027'))
    server=ThreadingHTTPServer(('0.0.0.0' if hosted else '127.0.0.1',port),Handler)
    print(f'J-Cinema: http://127.0.0.1:{port}',flush=True)
    if not hosted: Timer(1,lambda:webbrowser.open(f'http://127.0.0.1:{port}')).start()
    server.serve_forever()
