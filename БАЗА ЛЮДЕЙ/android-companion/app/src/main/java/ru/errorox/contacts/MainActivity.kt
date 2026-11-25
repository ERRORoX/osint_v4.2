package ru.errorox.contacts

import android.Manifest
import android.app.Activity
import android.os.Bundle
import android.content.pm.PackageManager
import android.widget.TextView

class MainActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val status = TextView(this).apply {
            textSize = 18f
            setPadding(32, 48, 32, 32)
            text = "ERRORoX Contacts\n\nДля автоматической синхронизации разрешите доступ к контактам. После этого подключайте телефон к ноутбуку по USB с включённой USB-отладкой."
        }
        setContentView(status)
        if (checkSelfPermission(Manifest.permission.READ_CONTACTS) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(arrayOf(Manifest.permission.READ_CONTACTS), 10)
        } else {
            status.append("\n\nДоступ к контактам разрешён.")
        }
    }
}
