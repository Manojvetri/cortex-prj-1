package dev.portfolio.shilpakala

import android.Manifest
import android.content.ContentValues
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Matrix
import android.graphics.Paint
import android.net.Uri
import android.os.Bundle
import android.provider.MediaStore
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.camera.core.CameraSelector
import androidx.camera.core.ImageCapture
import androidx.camera.core.ImageCaptureException
import androidx.camera.core.Preview
import androidx.camera.lifecycle.ProcessCameraProvider
import androidx.camera.view.PreviewView
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.DisposableEffect
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import androidx.compose.ui.viewinterop.AndroidView
import androidx.core.content.ContextCompat
import androidx.exifinterface.media.ExifInterface
import androidx.room.Dao
import androidx.room.Database
import androidx.room.Entity
import androidx.room.Insert
import androidx.room.PrimaryKey
import androidx.room.Query
import androidx.room.Room
import androidx.room.RoomDatabase
import java.io.File
import java.io.IOException
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.flow.Flow
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext

@Entity
data class ExportedPhoto(
    @PrimaryKey val uri: String,
    val brand: String,
    val savedAt: Long
)

@Dao
interface PhotoDao {
    @Insert suspend fun insert(photo: ExportedPhoto)
    @Query("SELECT * FROM ExportedPhoto ORDER BY savedAt DESC LIMIT 10")
    fun recent(): Flow<List<ExportedPhoto>>
}

@Database(entities = [ExportedPhoto::class], version = 1, exportSchema = false)
abstract class PhotoDatabase : RoomDatabase() {
    abstract fun photos(): PhotoDao
}

class MainActivity : ComponentActivity() {
    private val database by lazy {
        Room.databaseBuilder(applicationContext, PhotoDatabase::class.java, "exports.db").build()
    }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContent { MaterialTheme { CameraScreen() } }
    }

    @Composable
    private fun CameraScreen() {
        val cameraPermission = Manifest.permission.CAMERA
        var allowed by remember {
            mutableStateOf(checkSelfPermission(cameraPermission) == PackageManager.PERMISSION_GRANTED)
        }
        val permission = rememberLauncherForActivityResult(ActivityResultContracts.RequestPermission()) {
            allowed = it
        }
        val scope = rememberCoroutineScope()
        val recent by database.photos().recent().collectAsState(initial = emptyList())
        val view = remember { PreviewView(this) }
        var capture by remember { mutableStateOf<ImageCapture?>(null) }
        var brand by remember { mutableStateOf("") }
        var status by remember { mutableStateOf("") }
        var busy by remember { mutableStateOf(false) }

        if (allowed) {
            DisposableEffect(view) {
                val future = ProcessCameraProvider.getInstance(this@MainActivity)
                val preview = Preview.Builder().build()
                val camera = ImageCapture.Builder().build()
                var disposed = false
                var provider: ProcessCameraProvider? = null
                future.addListener({
                    if (!disposed) {
                        try {
                            provider = future.get()
                            preview.setSurfaceProvider(view.surfaceProvider)
                            provider?.bindToLifecycle(this@MainActivity, CameraSelector.DEFAULT_BACK_CAMERA,
                                preview, camera)
                            capture = camera
                        } catch (_: Exception) {
                            status = "The rear camera is unavailable."
                        }
                    }
                }, ContextCompat.getMainExecutor(this@MainActivity))
                onDispose {
                    disposed = true
                    provider?.unbind(preview, camera)
                    capture = null
                }
            }
        }

        Column(
            Modifier.verticalScroll(rememberScrollState()).padding(20.dp),
            verticalArrangement = Arrangement.spacedBy(12.dp)
        ) {
            Text("Shilpa-Kala", style = MaterialTheme.typography.headlineMedium)
            Text("Add your brand to a product photo and save it to your gallery.")
            if (allowed) {
                AndroidView(factory = { view }, modifier = Modifier.fillMaxWidth().height(320.dp))
            } else {
                Button(onClick = { permission.launch(cameraPermission) }) { Text("Enable camera") }
            }
            OutlinedTextField(value = brand, onValueChange = { if (it.length <= 40) brand = it },
                label = { Text("Brand name") }, singleLine = true, modifier = Modifier.fillMaxWidth())
            Button(enabled = capture != null && brand.isNotBlank() && !busy, onClick = {
                val imageCapture = capture ?: return@Button
                val label = brand.trim()
                val file = try {
                    File.createTempFile("capture-", ".jpg", cacheDir)
                } catch (_: IOException) {
                    status = "Could not create a temporary photo."
                    return@Button
                }
                busy = true
                status = "Capturing photo…"
                view.display?.let { imageCapture.targetRotation = it.rotation }
                imageCapture.takePicture(
                    ImageCapture.OutputFileOptions.Builder(file).build(),
                    ContextCompat.getMainExecutor(this@MainActivity),
                    object : ImageCapture.OnImageSavedCallback {
                        override fun onError(exception: ImageCaptureException) {
                            file.delete()
                            busy = false
                            status = "Capture failed. Try again."
                        }

                        override fun onImageSaved(output: ImageCapture.OutputFileResults) {
                            scope.launch {
                                try {
                                    withContext(Dispatchers.IO) {
                                        val uri = exportBrandedPhoto(applicationContext, file, label)
                                        try {
                                            database.photos().insert(ExportedPhoto(
                                                uri.toString(), label, System.currentTimeMillis()))
                                        } catch (failure: Exception) {
                                            contentResolver.delete(uri, null, null)
                                            throw failure
                                        }
                                    }
                                    status = "Photo saved to Pictures/ShilpaKala."
                                } catch (cancelled: kotlinx.coroutines.CancellationException) {
                                    throw cancelled
                                } catch (_: Exception) {
                                    status = "Could not save the photo."
                                } finally {
                                    file.delete()
                                    busy = false
                                }
                            }
                        }
                    }
                )
            }) { Text("Capture and brand") }
            if (status.isNotBlank()) Text(status)
            if (recent.isNotEmpty()) Text("Recent exports", style = MaterialTheme.typography.titleLarge)
            recent.forEach { photo ->
                TextButton(onClick = {
                    try {
                        startActivity(Intent(Intent.ACTION_VIEW).setDataAndType(Uri.parse(photo.uri), "image/jpeg")
                            .addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION))
                    } catch (_: Exception) {
                        status = "No viewer could open this photo."
                    }
                }) { Text(photo.brand) }
            }
        }
    }
}

private fun exportBrandedPhoto(context: Context, file: File, label: String): Uri {
    val bounds = BitmapFactory.Options().apply { inJustDecodeBounds = true }
    BitmapFactory.decodeFile(file.path, bounds)
    var sample = 1
    while (maxOf(bounds.outWidth, bounds.outHeight) / sample > 2400) sample *= 2
    val raw = BitmapFactory.decodeFile(file.path, BitmapFactory.Options().apply { inSampleSize = sample })
        ?: throw IOException("Could not decode photo")
    val exif = ExifInterface(file)
    val transform = Matrix().apply {
        if (exif.isFlipped) postScale(-1f, 1f)
        postRotate(exif.rotationDegrees.toFloat())
    }
    val rotated = Bitmap.createBitmap(raw, 0, 0, raw.width, raw.height, transform, true)
    val bitmap = rotated.copy(Bitmap.Config.ARGB_8888, true)
    if (rotated !== raw) rotated.recycle()
    raw.recycle()

    try {
        val canvas = Canvas(bitmap)
        val pad = bitmap.width * 0.045f
        val textPaint = Paint(Paint.ANTI_ALIAS_FLAG).apply {
            color = Color.WHITE
            textSize = bitmap.width * 0.063f
        }
        val maxTextWidth = bitmap.width - 4 * pad
        val measured = textPaint.measureText(label)
        if (measured > maxTextWidth) textPaint.textSize *= maxTextWidth / measured
        val baseline = bitmap.height - 2 * pad - textPaint.descent()
        val backing = Paint(Paint.ANTI_ALIAS_FLAG).apply { color = 0xAD13241D.toInt() }
        canvas.drawRoundRect(pad, baseline + textPaint.ascent() - pad,
            3 * pad + textPaint.measureText(label), bitmap.height - pad, pad, pad, backing)
        canvas.drawText(label, 2 * pad, baseline, textPaint)

        val resolver = context.contentResolver
        val values = ContentValues().apply {
            put(MediaStore.Images.Media.DISPLAY_NAME, "shilpakala-${System.currentTimeMillis()}.jpg")
            put(MediaStore.Images.Media.MIME_TYPE, "image/jpeg")
            put(MediaStore.Images.Media.RELATIVE_PATH, "Pictures/ShilpaKala")
            put(MediaStore.Images.Media.IS_PENDING, 1)
        }
        val uri = resolver.insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, values)
            ?: throw IOException("Could not create gallery entry")
        try {
            resolver.openOutputStream(uri)?.use {
                if (!bitmap.compress(Bitmap.CompressFormat.JPEG, 92, it)) throw IOException("Export failed")
            } ?: throw IOException("Could not open gallery entry")
            val visible = ContentValues().apply { put(MediaStore.Images.Media.IS_PENDING, 0) }
            if (resolver.update(uri, visible, null, null) != 1) throw IOException("Gallery update failed")
            return uri
        } catch (failure: Exception) {
            resolver.delete(uri, null, null)
            throw failure
        }
    } finally {
        bitmap.recycle()
    }
}
