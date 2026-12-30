package com.shahin.push

import io.flutter.embedding.engine.plugins.FlutterPlugin

class ShahinPushPlugin : FlutterPlugin {
    override fun onAttachedToEngine(binding: FlutterPlugin.FlutterPluginBinding) {
        // Firebase Messaging is registered by its own Flutter plugin.
    }

    override fun onDetachedFromEngine(binding: FlutterPlugin.FlutterPluginBinding) {
    }
}
