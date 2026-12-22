package org.bwp.welfare

import android.accounts.AccountManager
import android.app.Activity
import android.content.Context
import android.content.Intent
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.RectF
import android.graphics.Typeface
import android.graphics.pdf.PdfDocument
import android.net.Uri
import android.provider.OpenableColumns
import android.security.keystore.KeyGenParameterSpec
import android.security.keystore.KeyProperties
import android.util.Base64
import androidx.core.content.FileProvider
import io.flutter.embedding.android.FlutterActivity
import io.flutter.embedding.engine.FlutterEngine
import io.flutter.plugin.common.MethodChannel
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.FileOutputStream
import java.security.KeyStore
import java.security.MessageDigest
import javax.crypto.Cipher
import javax.crypto.KeyGenerator
import javax.crypto.SecretKey
import javax.crypto.spec.GCMParameterSpec

class MainActivity : FlutterActivity() {
    companion object {
        private const val SECURE_CHANNEL = "org.bwp.welfare/secure_storage"
        private const val PLATFORM_CHANNEL = "org.bwp.welfare/platform"
        private const val KEYSTORE_ALIAS = "bwp_welfare_token_aes_key_v1"
        private const val PREFS_NAME = "bwp_secure_vault"
        private const val PICK_KYC_DOCUMENT_REQUEST = 4109
        private const val PICK_GOOGLE_ACCOUNT_REQUEST = 4110
        private const val MAX_KYC_FILE_BYTES = 10 * 1024 * 1024L
    }

    private var pendingPickerResult: MethodChannel.Result? = null
    private var pendingGoogleAccountResult: MethodChannel.Result? = null

    override fun configureFlutterEngine(flutterEngine: FlutterEngine) {
        super.configureFlutterEngine(flutterEngine)

        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, SECURE_CHANNEL)
            .setMethodCallHandler { call, result ->
                when (call.method) {
                    "write" -> {
                        val key = call.argument<String>("key")
                        val value = call.argument<String>("value")
                        if (key == null || value == null) {
                            result.error("INVALID_ARGS", "Missing key or value", null)
                        } else {
                            try {
                                writeEncrypted(key, value)
                                result.success(true)
                            } catch (e: Exception) {
                                result.error("STORAGE_WRITE_ERROR", e.message, null)
                            }
                        }
                    }
                    "read" -> {
                        val key = call.argument<String>("key")
                        if (key == null) {
                            result.error("INVALID_ARGS", "Missing key", null)
                        } else {
                            try {
                                result.success(readEncrypted(key))
                            } catch (e: Exception) {
                                result.error("STORAGE_READ_ERROR", e.message, null)
                            }
                        }
                    }
                    "delete" -> {
                        val key = call.argument<String>("key")
                        if (key != null) {
                            getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
                                .edit()
                                .remove(key)
                                .apply()
                        }
                        result.success(true)
                    }
                    "deleteAll" -> {
                        getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
                            .edit()
                            .clear()
                            .apply()
                        result.success(true)
                    }
                    else -> result.notImplemented()
                }
            }

        MethodChannel(flutterEngine.dartExecutor.binaryMessenger, PLATFORM_CHANNEL)
            .setMethodCallHandler { call, result ->
                when (call.method) {
                    "pickKycDocument" -> {
                        if (pendingPickerResult != null) {
                            result.error("PICKER_ACTIVE", "Document picker already open", null)
                            return@setMethodCallHandler
                        }
                        pendingPickerResult = result
                        val intent = Intent(Intent.ACTION_OPEN_DOCUMENT).apply {
                            addCategory(Intent.CATEGORY_OPENABLE)
                            type = "*/*"
                            putExtra(
                                Intent.EXTRA_MIME_TYPES,
                                arrayOf("application/pdf", "image/jpeg", "image/png"),
                            )
                        }
                        startActivityForResult(intent, PICK_KYC_DOCUMENT_REQUEST)
                    }
                    "generateReceiptPdf" -> {
                        try {
                            @Suppress("UNCHECKED_CAST")
                            val args = call.arguments as? Map<String, Any?> ?: emptyMap()
                            val path = createReceiptPdf(args)
                            result.success(path)
                        } catch (e: Exception) {
                            result.error("PDF_ERROR", e.message, null)
                        }
                    }
                    "pickGoogleAccount" -> {
                        if (pendingGoogleAccountResult != null) {
                            result.error("GOOGLE_PICKER_ACTIVE", "Account picker already open", null)
                            return@setMethodCallHandler
                        }
                        pendingGoogleAccountResult = result
                        val intent = AccountManager.newChooseAccountIntent(
                            null,
                            null,
                            arrayOf("com.google"),
                            null,
                            null,
                            null,
                            null,
                        )
                        startActivityForResult(intent, PICK_GOOGLE_ACCOUNT_REQUEST)
                    }
                    "sharePdfFile" -> {
                        val filePath = call.argument<String>("filePath")
                        val title = call.argument<String>("title") ?: "BWP Donation Receipt"
                        if (filePath.isNullOrBlank()) {
                            result.error("INVALID_ARGS", "Missing filePath", null)
                        } else {
                            try {
                                sharePdf(filePath, title)
                                result.success(true)
                            } catch (e: Exception) {
                                result.error("SHARE_ERROR", e.message, null)
                            }
                        }
                    }
                    else -> result.notImplemented()
                }
            }
    }

    override fun onActivityResult(requestCode: Int, resultCode: Int, data: Intent?) {
        super.onActivityResult(requestCode, resultCode, data)
        if (requestCode == PICK_KYC_DOCUMENT_REQUEST) {
            val callback = pendingPickerResult
            pendingPickerResult = null
            if (callback == null) return

            if (resultCode != Activity.RESULT_OK || data?.data == null) {
                callback.success(null)
                return
            }

            try {
                val uri: Uri = data.data!!
                val info = inspectDocumentUri(uri)
                callback.success(info)
            } catch (e: Exception) {
                callback.error("PICKER_READ_ERROR", e.message, null)
            }
        } else if (requestCode == PICK_GOOGLE_ACCOUNT_REQUEST) {
            val callback = pendingGoogleAccountResult
            pendingGoogleAccountResult = null
            if (callback == null) return

            if (resultCode != Activity.RESULT_OK || data == null) {
                callback.success(null)
                return
            }

            val accountName = data.getStringExtra(AccountManager.KEY_ACCOUNT_NAME)
            if (accountName.isNullOrBlank()) {
                callback.success(null)
                return
            }
            val displayName = accountName
                .substringBefore("@")
                .split('.', '_', '-')
                .filter { it.isNotBlank() }
                .joinToString(" ") { part ->
                    part.replaceFirstChar { ch -> ch.uppercase() }
                }
                .ifBlank { "BWP Member" }
            callback.success(
                mapOf(
                    "email" to accountName.trim().lowercase(),
                    "fullName" to displayName,
                ),
            )
        }
    }

    private fun inspectDocumentUri(uri: Uri): Map<String, Any> {
        var fileName = "kyc_document"
        var sizeBytes = 0L
        contentResolver.query(uri, null, null, null, null)?.use { cursor ->
            if (cursor.moveToFirst()) {
                val nameIndex = cursor.getColumnIndex(OpenableColumns.DISPLAY_NAME)
                val sizeIndex = cursor.getColumnIndex(OpenableColumns.SIZE)
                if (nameIndex >= 0) {
                    fileName = cursor.getString(nameIndex) ?: fileName
                }
                if (sizeIndex >= 0) {
                    sizeBytes = cursor.getLong(sizeIndex)
                }
            }
        }
        val mimeType = contentResolver.getType(uri) ?: "application/octet-stream"
        val digest = MessageDigest.getInstance("SHA-256")
        val output = ByteArrayOutputStream()
        var totalRead = 0L
        contentResolver.openInputStream(uri)?.use { stream ->
            val buffer = ByteArray(8192)
            var bytesRead: Int
            while (stream.read(buffer).also { bytesRead = it } != -1) {
                totalRead += bytesRead
                if (totalRead > MAX_KYC_FILE_BYTES) {
                    throw IllegalArgumentException("KYC document exceeds the 10 MB size limit.")
                }
                digest.update(buffer, 0, bytesRead)
                output.write(buffer, 0, bytesRead)
            }
        } ?: throw IllegalStateException("Could not read the selected document.")
        if (totalRead <= 0L) {
            throw IllegalArgumentException("The selected KYC document is empty.")
        }
        sizeBytes = totalRead
        val sha256 = digest.digest().joinToString("") { "%02x".format(it) }
        return mapOf(
            "fileName" to fileName,
            "mimeType" to mimeType,
            "sizeBytes" to sizeBytes,
            "sha256" to sha256,
            "bytes" to output.toByteArray(),
        )
    }

    private fun getOrCreateSecretKey(): SecretKey {
        val keyStore = KeyStore.getInstance("AndroidKeyStore").apply { load(null) }
        val existing = keyStore.getEntry(KEYSTORE_ALIAS, null) as? KeyStore.SecretKeyEntry
        if (existing != null) {
            return existing.secretKey
        }
        val generator = KeyGenerator.getInstance(KeyProperties.KEY_ALGORITHM_AES, "AndroidKeyStore")
        val spec = KeyGenParameterSpec.Builder(
            KEYSTORE_ALIAS,
            KeyProperties.PURPOSE_ENCRYPT or KeyProperties.PURPOSE_DECRYPT,
        )
            .setBlockModes(KeyProperties.BLOCK_MODE_GCM)
            .setEncryptionPaddings(KeyProperties.ENCRYPTION_PADDING_NONE)
            .setKeySize(256)
            .build()
        generator.init(spec)
        return generator.generateKey()
    }

    private fun writeEncrypted(key: String, plainText: String) {
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.ENCRYPT_MODE, getOrCreateSecretKey())
        val iv = cipher.iv
        val cipherText = cipher.doFinal(plainText.toByteArray(Charsets.UTF_8))
        val encoded = "${Base64.encodeToString(iv, Base64.NO_WRAP)}:${Base64.encodeToString(cipherText, Base64.NO_WRAP)}"
        getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE)
            .edit()
            .putString(key, encoded)
            .apply()
    }

    private fun readEncrypted(key: String): String? {
        val encoded = getSharedPreferences(PREFS_NAME, Context.MODE_PRIVATE).getString(key, null)
            ?: return null
        val parts = encoded.split(":")
        if (parts.size != 2) return null
        val iv = Base64.decode(parts[0], Base64.NO_WRAP)
        val cipherText = Base64.decode(parts[1], Base64.NO_WRAP)
        val cipher = Cipher.getInstance("AES/GCM/NoPadding")
        cipher.init(Cipher.DECRYPT_MODE, getOrCreateSecretKey(), GCMParameterSpec(128, iv))
        val plainBytes = cipher.doFinal(cipherText)
        return String(plainBytes, Charsets.UTF_8)
    }

    private fun createReceiptPdf(args: Map<String, Any?>): String {
        val receiptNo = args["receiptNumber"]?.toString() ?: "BWP-RCPT"
        val donorName = args["donorName"]?.toString() ?: "BWP Donor"
        val donorEmail = args["donorEmail"]?.toString() ?: ""
        val amountDisplay = args["amountDisplay"]?.toString() ?: "₹0.00"
        val dateDisplay = args["dateDisplay"]?.toString() ?: ""
        val paymentRef = args["paymentReference"]?.toString() ?: ""
        val statusLabel = args["status"]?.toString() ?: "PAID"
        @Suppress("UNCHECKED_CAST")
        val lines = args["allocations"] as? List<String> ?: emptyList()

        val document = PdfDocument()
        val pageInfo = PdfDocument.PageInfo.Builder(595, 842, 1).create()
        val page = document.startPage(pageInfo)
        val canvas: Canvas = page.canvas

        val bgPaint = Paint().apply { color = Color.parseColor("#FAF7F2") }
        canvas.drawRect(0f, 0f, 595f, 842f, bgPaint)

        val headerPaint = Paint().apply { color = Color.parseColor("#6B1D2F") }
        canvas.drawRoundRect(RectF(28f, 28f, 567f, 138f), 16f, 16f, headerPaint)

        val accentPaint = Paint().apply { color = Color.parseColor("#F59E0B") }
        canvas.drawCircle(78f, 83f, 24f, accentPaint)

        val titlePaint = Paint().apply {
            color = Color.WHITE
            textSize = 20f
            typeface = Typeface.create(Typeface.DEFAULT, Typeface.BOLD)
        }
        canvas.drawText("BUDDHIST WELFARE PROGRAM (BWP)", 118f, 75f, titlePaint)

        val subtitlePaint = Paint().apply {
            color = Color.parseColor("#FDE68A")
            textSize = 12f
        }
        canvas.drawText("Official Digital Donation Receipt & Seva Certificate", 118f, 100f, subtitlePaint)

        val cardPaint = Paint().apply { color = Color.WHITE }
        canvas.drawRoundRect(RectF(28f, 158f, 567f, 760f), 14f, 14f, cardPaint)

        val labelPaint = Paint().apply {
            color = Color.parseColor("#665E57")
            textSize = 11f
        }
        val valuePaint = Paint().apply {
            color = Color.parseColor("#1C1917")
            textSize = 14f
            typeface = Typeface.create(Typeface.DEFAULT, Typeface.BOLD)
        }

        var y = 198f
        fun drawField(label: String, value: String) {
            canvas.drawText(label, 52f, y, labelPaint)
            canvas.drawText(value, 52f, y + 18f, valuePaint)
            y += 50f
        }

        drawField("Receipt Number", receiptNo)
        drawField("Donor Name", donorName)
        if (donorEmail.isNotBlank()) {
            drawField("Registered Email", donorEmail)
        }
        drawField("Verified Amount", amountDisplay)
        drawField("Verification Status", statusLabel)
        drawField("Date & Time (UTC/Local)", dateDisplay)
        drawField("Verification / Ledger Reference", paymentRef)

        canvas.drawText("Allocated Welfare Causes", 52f, y + 4f, labelPaint)
        y += 24f
        val itemPaint = Paint().apply {
            color = Color.parseColor("#1C1917")
            textSize = 12.5f
        }
        for (line in lines.take(10)) {
            canvas.drawText("• $line", 60f, y, itemPaint)
            y += 22f
        }

        val footerPaint = Paint().apply {
            color = Color.parseColor("#0F766E")
            textSize = 11f
            typeface = Typeface.create(Typeface.DEFAULT, Typeface.BOLD)
        }
        canvas.drawText(
            "Verified by BWP Append-Only Financial Ledger • Compassion in Action",
            52f,
            795f,
            footerPaint,
        )

        document.finishPage(page)

        val outDir = File(cacheDir, "receipts").apply { mkdirs() }
        val safeName = receiptNo.replace(Regex("[^A-Za-z0-9_-]"), "_")
        val outFile = File(outDir, "$safeName.pdf")
        FileOutputStream(outFile).use { stream ->
            document.writeTo(stream)
        }
        document.close()
        return outFile.absolutePath
    }

    private fun sharePdf(filePath: String, title: String) {
        val file = File(filePath)
        val uri = FileProvider.getUriForFile(this, "${packageName}.fileprovider", file)
        val shareIntent = Intent(Intent.ACTION_SEND).apply {
            type = "application/pdf"
            putExtra(Intent.EXTRA_STREAM, uri)
            putExtra(Intent.EXTRA_SUBJECT, title)
            addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        }
        startActivity(Intent.createChooser(shareIntent, title))
    }
}
