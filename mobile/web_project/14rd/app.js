const API_KEY = "febf3515e7134ba9b167c547c512dce7";
const GG_BASE = "https://openapi.gg.go.kr";

const state = {
  service: "Ggtouristattr",
  label: "경기도 관광명소",
  rows: [],
  filteredRows: [],
  activeRow: null
};

// Elements
const copyKeyBtn = document.getElementById("copy-key-btn");
const navLinks = document.querySelectorAll(".nav-link[data-service]");
const heroSearchForm = document.getElementById("hero-search-form");
const heroSigunInput = document.getElementById("hero-sigun-input");
const regionPills = document.querySelectorAll(".region-pill");
const themeCards = document.querySelectorAll(".theme-card");
const filterTabs = document.querySelectorAll(".filter-tab");
const sigunInput = document.getElementById("sigun-input");
const keywordInput = document.getElementById("keyword-input");
const fetchBtn = document.getElementById("fetch-btn");
const alertBox = document.getElementById("alert-box");
const resultsHeading = document.getElementById("results-heading");
const resultsSummary = document.getElementById("results-summary");
const cardsGrid = document.getElementById("cards-grid");
const toggleJsonBtn = document.getElementById("toggle-json-btn");
const jsonDrawer = document.getElementById("json-drawer");
const copyJsonBtn = document.getElementById("copy-json-btn");
const rawJsonEl = document.getElementById("raw-json");

const customUrlBox = document.getElementById("custom-url-box");
const customUrlInput = document.getElementById("custom-url-input");
const pindexInput = document.getElementById("pindex-input");
const psizeInput = document.getElementById("psize-input");
const typeSelect = document.getElementById("type-select");
const copyUrlBtn = document.getElementById("copy-url-btn");
const resetBtn = document.getElementById("reset-btn");
const endpointPreview = document.getElementById("endpoint-preview");

// Modal
const detailModal = document.getElementById("detail-modal");
const modalBadge = document.getElementById("modal-badge");
const modalTitle = document.getElementById("modal-title");
const modalBody = document.getElementById("modal-body");
const closeModalBtn = document.getElementById("close-modal-btn");
const modalDoneBtn = document.getElementById("modal-done-btn");
const modalCopyBtn = document.getElementById("modal-copy-btn");

function showAlert(msg, type = "info") {
  alertBox.textContent = msg;
  alertBox.classList.remove("hidden", "error", "success");
  if (type === "error") alertBox.classList.add("error");
  if (type === "success") alertBox.classList.add("success");
}

function hideAlert() {
  alertBox.classList.add("hidden");
  alertBox.textContent = "";
}

function syncServiceSelection(service, label, shouldScroll = false) {
  state.service = service;
  state.label = label;

  navLinks.forEach((a) => a.classList.toggle("active", a.dataset.service === service));
  themeCards.forEach((c) => c.classList.toggle("active", c.dataset.service === service));
  filterTabs.forEach((t) => t.classList.toggle("active", t.dataset.service === service));

  if (service === "custom") {
    customUrlBox.classList.remove("hidden");
  } else {
    customUrlBox.classList.add("hidden");
  }

  resultsHeading.textContent = label;
  updatePreview();

  if (shouldScroll) {
    document.getElementById("explore")?.scrollIntoView({ behavior: "smooth" });
  }
}

function buildRequestUrl() {
  let base = "";
  if (state.service === "custom") {
    base = customUrlInput.value.trim();
    if (!base) return "";
  } else {
    base = `${GG_BASE}/${state.service}`;
  }

  try {
    const url = new URL(base);
    url.searchParams.set("KEY", API_KEY);
    url.searchParams.set("Type", typeSelect.value || "json");
    url.searchParams.set("pIndex", pindexInput.value || "1");
    url.searchParams.set("pSize", psizeInput.value || "12");

    const sigun = sigunInput.value.trim();
    if (sigun) {
      url.searchParams.set("SIGUN_NM", sigun);
    }
    return url.toString();
  } catch {
    return "";
  }
}

function updatePreview() {
  const url = buildRequestUrl();
  endpointPreview.textContent = url
    ? `요청 URL: ${url}`
    : "요청 URL: 직접 입력 탭에서 Endpoint URL을 입력해 주세요.";
}

function extractRows(jsonData) {
  if (!jsonData || typeof jsonData !== "object") return [];
  for (const key of Object.keys(jsonData)) {
    const val = jsonData[key];
    if (Array.isArray(val)) {
      for (const item of val) {
        if (item && Array.isArray(item.row)) {
          return item.row;
        }
      }
    }
  }
  return [];
}

function pickField(row, keys, fallback = "") {
  for (const k of keys) {
    if (row[k] !== undefined && row[k] !== null && String(row[k]).trim() !== "") {
      return String(row[k]).trim();
    }
  }
  return fallback;
}

function escapeHtml(str) {
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function applyKeywordFilter() {
  const kw = keywordInput.value.trim().toLowerCase();
  if (!kw) {
    state.filteredRows = [...state.rows];
  } else {
    state.filteredRows = state.rows.filter((row) =>
      Object.values(row).some((v) => v && String(v).toLowerCase().includes(kw))
    );
  }
  renderCards(state.filteredRows);
}

function renderCards(rows) {
  resultsSummary.textContent = `전체 ${state.rows.length}건 중 ${rows.length}건 표시`;

  if (!rows.length) {
    cardsGrid.innerHTML = `
      <div class="empty-state">
        조회된 관광 데이터가 없습니다. 시·군명이나 검색어를 확인하거나 [목록 불러오기]를 눌러보세요.
      </div>
    `;
    return;
  }

  cardsGrid.innerHTML = rows
    .map((row, idx) => {
      const title = pickField(
        row,
        ["TOUR_NM", "ATTR_NM", "SPOT_NM", "COURSE_NM", "CULTURAL_NM", "CMPG_NM", "BIZPLC_NM", "FACLT_NM"],
        `관광 항목 #${idx + 1}`
      );
      const sigun = pickField(row, ["SIGUN_NM"], state.label);
      const addr = pickField(
        row,
        ["REFINE_ROADNM_ADDR", "REFINE_LOTNO_ADDR", "ADDR", "LOCPLC_ROADNM_ADDR", "LOCPLC_LOTNO_ADDR"],
        "주소 정보 없음"
      );
      const tel = pickField(row, ["TELNO", "MANAGE_TELNO", "CONTCT_NO"], "");
      const desc = pickField(row, ["TOUR_INFO", "CNTNTS", "COURSE_INFO", "RM_MATR", "DETAIL_INFO"], "");

      return `
        <article class="tour-card">
          <div>
            <span class="card-badge">${escapeHtml(sigun)}</span>
            <h3 class="card-title">${escapeHtml(title)}</h3>
          </div>

          <div class="card-info">
            <div><strong>주소:</strong> ${escapeHtml(addr)}</div>
            ${tel ? `<div><strong>연락처:</strong> ${escapeHtml(tel)}</div>` : ""}
            ${desc ? `<p class="card-desc">${escapeHtml(desc)}</p>` : ""}
          </div>

          <div class="card-foot">
            <button type="button" class="card-more-btn" data-index="${idx}">자세히 보기</button>
          </div>
        </article>
      `;
    })
    .join("");

  document.querySelectorAll(".card-more-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      openModal(state.filteredRows[Number(btn.dataset.index)]);
    });
  });
}

function openModal(row) {
  if (!row) return;
  state.activeRow = row;

  const title = pickField(
    row,
    ["TOUR_NM", "ATTR_NM", "SPOT_NM", "COURSE_NM", "CULTURAL_NM", "CMPG_NM", "BIZPLC_NM", "FACLT_NM"],
    "상세 정보"
  );
  modalBadge.textContent = pickField(row, ["SIGUN_NM"], state.label);
  modalTitle.textContent = title;

  const entries = Object.entries(row).filter(([, v]) => v !== null && v !== undefined && String(v).trim() !== "");
  modalBody.innerHTML = entries
    .map(
      ([k, v]) => `
      <div class="kv-row">
        <span class="kv-key">${escapeHtml(k)}</span>
        <span class="kv-val">${escapeHtml(String(v))}</span>
      </div>
    `
    )
    .join("");

  detailModal.classList.remove("hidden");
}

function closeModal() {
  detailModal.classList.add("hidden");
  state.activeRow = null;
}

async function fetchTourismList() {
  const url = buildRequestUrl();
  if (!url) {
    showAlert("직접 입력 탭에서는 올바른 Endpoint URL을 입력해 주세요.", "error");
    return;
  }

  showAlert(`${state.label} 목록을 불러오는 중입니다...`, "info");
  cardsGrid.innerHTML = `<div class="empty-state">데이터를 불러오는 중입니다...</div>`;

  try {
    const res = await fetch(url);
    const text = await res.text();
    if (!res.ok) throw new Error(`HTTP ${res.status}`);

    if ((typeSelect.value || "json") === "json") {
      const jsonData = JSON.parse(text);
      state.rows = extractRows(jsonData);
      rawJsonEl.textContent = JSON.stringify(jsonData, null, 2);
      applyKeywordFilter();
    } else {
      state.rows = [];
      state.filteredRows = [];
      renderCards([]);
      rawJsonEl.textContent = text;
      jsonDrawer.classList.remove("hidden");
      toggleJsonBtn.textContent = "JSON 응답 숨기기";
    }

    hideAlert();
  } catch (err) {
    state.rows = [];
    state.filteredRows = [];
    renderCards([]);
    rawJsonEl.textContent = err.message;
    showAlert(`조회 실패: ${err.message} (서비스명이나 CORS 여부를 확인해 주세요)`, "error");
  }
}

// Events
navLinks.forEach((link) => {
  link.addEventListener("click", () => {
    syncServiceSelection(link.dataset.service, link.dataset.label, false);
  });
});

themeCards.forEach((card) => {
  card.addEventListener("click", () => {
    syncServiceSelection(card.dataset.service, card.dataset.label, true);
    fetchTourismList();
  });
});

filterTabs.forEach((tab) => {
  tab.addEventListener("click", () => {
    syncServiceSelection(tab.dataset.service, tab.dataset.label, false);
  });
});

regionPills.forEach((pill) => {
  pill.addEventListener("click", () => {
    regionPills.forEach((p) => p.classList.remove("active"));
    pill.classList.add("active");
    sigunInput.value = pill.dataset.sigun;
    heroSigunInput.value = pill.dataset.sigun;
    updatePreview();
  });
});

heroSearchForm.addEventListener("submit", (e) => {
  e.preventDefault();
  sigunInput.value = heroSigunInput.value.trim();
  updatePreview();
  document.getElementById("explore")?.scrollIntoView({ behavior: "smooth" });
  fetchTourismList();
});

[customUrlInput, sigunInput, pindexInput, psizeInput, typeSelect].forEach((el) => {
  el.addEventListener("input", updatePreview);
  el.addEventListener("change", updatePreview);
});

keywordInput.addEventListener("input", applyKeywordFilter);
fetchBtn.addEventListener("click", fetchTourismList);

copyKeyBtn.addEventListener("click", async () => {
  await navigator.clipboard.writeText(API_KEY);
  showAlert("경기데이터드림 인증키가 복사되었습니다.", "success");
});

copyUrlBtn.addEventListener("click", async () => {
  const url = buildRequestUrl();
  if (!url) {
    showAlert("복사할 요청 URL이 없습니다.", "error");
    return;
  }
  await navigator.clipboard.writeText(url);
  showAlert("요청 URL이 복사되었습니다.", "success");
});

resetBtn.addEventListener("click", () => {
  sigunInput.value = "";
  heroSigunInput.value = "";
  keywordInput.value = "";
  pindexInput.value = "1";
  psizeInput.value = "12";
  customUrlInput.value = "";
  regionPills.forEach((p, idx) => p.classList.toggle("active", idx === 0));
  updatePreview();
  hideAlert();
});

toggleJsonBtn.addEventListener("click", () => {
  jsonDrawer.classList.toggle("hidden");
  toggleJsonBtn.textContent = jsonDrawer.classList.contains("hidden") ? "JSON 응답 보기" : "JSON 응답 숨기기";
});

copyJsonBtn.addEventListener("click", async () => {
  if (!rawJsonEl.textContent) return;
  await navigator.clipboard.writeText(rawJsonEl.textContent);
  showAlert("JSON 응답이 복사되었습니다.", "success");
});

closeModalBtn.addEventListener("click", closeModal);
modalDoneBtn.addEventListener("click", closeModal);
detailModal.addEventListener("click", (e) => {
  if (e.target === detailModal) closeModal();
});
modalCopyBtn.addEventListener("click", async () => {
  if (!state.activeRow) return;
  await navigator.clipboard.writeText(JSON.stringify(state.activeRow, null, 2));
  showAlert("항목 정보가 복사되었습니다.", "success");
});

// Init
updatePreview();
renderCards([]);