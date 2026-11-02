package com.example.a9rd

import android.os.Bundle
import android.view.View
import android.widget.EditText
import android.widget.Toast
import androidx.activity.enableEdgeToEdge
import androidx.appcompat.app.AppCompatActivity
import androidx.core.view.ViewCompat
import androidx.core.view.WindowInsetsCompat

class MainActivity : AppCompatActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        setContentView(R.layout.activity_main)
        ViewCompat.setOnApplyWindowInsetsListener(findViewById(R.id.main)) { v, insets ->
            val systemBars = insets.getInsets(WindowInsetsCompat.Type.systemBars())
            v.setPadding(systemBars.left, systemBars.top, systemBars.right, systemBars.bottom)
            insets
        }
    }

    fun onClickSum(view: View) {

        val num1EditText = findViewById<EditText>(R.id.num1)
        val num2EditText = findViewById<EditText>(R.id.num2)

        val str1 = num1EditText.text.toString()
        val str2 = num2EditText.text.toString()

        if (str1.isNotEmpty() && str2.isNotEmpty()) {
            val num1 = str1.toInt()
            val num2 = str2.toInt()
            val sum = num1 + num2

            Toast.makeText(this, "두 수의 합은: $sum", Toast.LENGTH_SHORT).show()
        } else {
            Toast.makeText(this, "숫자를 입력해주세요!", Toast.LENGTH_SHORT).show()
        }
    }
}