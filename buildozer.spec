[app]
title = Reporte REM
package.name = reporterem
package.domain = com.remindustries
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,ttf
version = 1.0

icon.filename = %(source.dir)s/logo.png

requirements = python3,kivy,fpdf,openpyxl,et_xmlfile,pillow

orientation = portrait
fullscreen = 0

android.permissions = INTERNET,WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE
android.api = 33
android.minapi = 21
android.ndk = 25b
android.archs = arm64-v8a
android.allow_backup = True
android.accept_sdk_license = True
android.sdk_path = /usr/local/lib/android/sdk
android.skip_update = True

[buildozer]
log_level = 1
warn_on_root = 1
