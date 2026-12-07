[app]
title = Coinbound
package.name = coinbound
package.domain = org.soysaucepickle
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,wav,mp3,ogg,ttf,json
version = 1.0
requirements = python3,pygame
orientation = landscape
fullscreen = 1
android.permissions = INTERNET
android.accept_sdk_license = True
android.api = 33
android.minapi = 21
android.ndk = 25b
android.archs = arm64-v8a

[buildozer]
log_level = 2
warn_on_root = 1
