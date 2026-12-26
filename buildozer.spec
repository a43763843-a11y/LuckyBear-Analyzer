[app]
title = LuckyBear Analyzer PRO
package.name = luckybearanalyzer
package.domain = org.luckybear.tools
source.dir = .
source.include_exts = py,png,jpg,kv,atlas
version = 1.0.0
requirements = python3,kivy
orientation = portrait
fullscreen = 0
android.api = 35
android.sdk_path = /usr/local/lib/android/sdk
android.build_tools_version = 35.0.0
# Python 3.14 needs Android API 24+.
android.minapi = 24
android.ndk = 28c
android.ndk_api = 24
android.archs = arm64-v8a, armeabi-v7a
android.allow_backup = True
android.accept_sdk_license = True
# Use the p4a branch containing the Android Python 3.14 wheel-tag fix.
p4a.branch = develop

[buildozer]
log_level = 2
warn_on_root = 1
