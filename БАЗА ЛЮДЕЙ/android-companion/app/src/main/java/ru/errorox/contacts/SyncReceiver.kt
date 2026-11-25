package ru.errorox.contacts

import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.provider.ContactsContract
import java.io.File

class SyncReceiver : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent?) {
        if (context.checkSelfPermission(android.Manifest.permission.READ_CONTACTS) != PackageManager.PERMISSION_GRANTED) return
        val output = StringBuilder()
        val resolver = context.contentResolver
        val cursor = resolver.query(
            ContactsContract.Contacts.CONTENT_URI,
            arrayOf(ContactsContract.Contacts._ID, ContactsContract.Contacts.DISPLAY_NAME),
            null, null, null
        ) ?: return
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
        File(context.filesDir, "contacts.vcf").writeText(output.toString(), Charsets.UTF_8)
    }

    private fun escape(value: String): String = value.replace("\\", "\\\\").replace("\n", "\\n").replace(";", "\\;").replace(",", "\\,")
}
