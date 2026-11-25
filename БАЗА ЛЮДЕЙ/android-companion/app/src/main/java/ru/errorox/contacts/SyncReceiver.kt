package ru.errorox.contacts

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.provider.ContactsContract
import java.io.File
import kotlin.concurrent.thread

class SyncReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent?) {
        if (intent?.action != "ru.errorox.contacts.SYNC") return

        val pending = goAsync()
        val appContext = context.applicationContext
        thread(name = "ERRORoX-contacts-export") {
            try {
                if (appContext.checkSelfPermission(android.Manifest.permission.READ_CONTACTS) != PackageManager.PERMISSION_GRANTED) {
                    return@thread
                }

                val vcard = exportContacts(appContext)
                val target = File(appContext.filesDir, "contacts.vcf")
                val temporary = File(appContext.filesDir, "contacts.vcf.tmp")
                temporary.writeText(vcard, Charsets.UTF_8)
                if (target.exists() && !target.delete()) {
                    throw IllegalStateException("Не удалось заменить предыдущий VCF")
                }
                if (!temporary.renameTo(target)) {
                    throw IllegalStateException("Не удалось сохранить VCF")
                }
            } catch (_: Exception) {
                // Ошибка будет обнаружена watcher-ом по отсутствию готового файла.
            } finally {
                pending.finish()
            }
        }
    }

    private fun exportContacts(context: Context): String {
        val output = StringBuilder()
        val resolver = context.contentResolver
        val cursor = resolver.query(
            ContactsContract.Contacts.CONTENT_URI,
            arrayOf(ContactsContract.Contacts._ID, ContactsContract.Contacts.DISPLAY_NAME),
            null, null, null
        ) ?: return ""

        cursor.use { people ->
            while (people.moveToNext()) {
                val id = people.getString(0) ?: continue
                val name = people.getString(1).orEmpty()
                val phones = mutableListOf<String>()
                val phoneCursor = resolver.query(
                    ContactsContract.CommonDataKinds.Phone.CONTENT_URI,
                    arrayOf(ContactsContract.CommonDataKinds.Phone.NUMBER),
                    "${ContactsContract.CommonDataKinds.Phone.CONTACT_ID}=?", arrayOf(id), null
                )
                phoneCursor?.use { c -> while (c.moveToNext()) c.getString(0)?.let { phones.add(it) } }

                val emails = mutableListOf<String>()
                val emailCursor = resolver.query(
                    ContactsContract.CommonDataKinds.Email.CONTENT_URI,
                    arrayOf(ContactsContract.CommonDataKinds.Email.ADDRESS),
                    "${ContactsContract.CommonDataKinds.Email.CONTACT_ID}=?", arrayOf(id), null
                )
                emailCursor?.use { c -> while (c.moveToNext()) c.getString(0)?.let { emails.add(it) } }

                if (phones.isEmpty() && emails.isEmpty()) continue
                output.append("BEGIN:VCARD\r\nVERSION:3.0\r\n")
                output.append("FN:${escape(name)}\r\n")
                phones.distinct().forEach { output.append("TEL;TYPE=CELL:${escape(it)}\r\n") }
                emails.distinct().forEach { output.append("EMAIL:${escape(it)}\r\n") }
                output.append("END:VCARD\r\n")
            }
        }
        return output.toString()
    }

    private fun escape(value: String): String = value
        .replace("\\", "\\\\")
        .replace("\n", "\\n")
        .replace(";", "\\;")
        .replace(",", "\\,")
}
