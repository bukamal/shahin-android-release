import 'dart:io';

import 'package:flet/flet.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

const MethodChannel _channel = MethodChannel('shahin/update');

class ShahinUpdateControl extends StatefulWidget {
  final Control? parent;
  final Control control;
  final List<Control> children;
  final FletControlBackend backend;

  const ShahinUpdateControl({
    super.key,
    required this.parent,
    required this.control,
    required this.children,
    required this.backend,
  });

  @override
  State<ShahinUpdateControl> createState() => _ShahinUpdateControlState();
}

class _ShahinUpdateControlState extends State<ShahinUpdateControl> {
  @override
  void initState() {
    super.initState();
    widget.backend.subscribeMethods(widget.control.id, handleMethod);
  }

  @override
  Widget build(BuildContext context) => const SizedBox.shrink();

  Future<String?> handleMethod(String method, Map<String, String> args) async {
    if (method == 'install_apk') {
      if (!Platform.isAndroid) return 'error:تثبيت APK متاح على أندرويد فقط';
      final result = await _channel.invokeMethod<String>('install_apk', {'path': args['path'] ?? ''});
      return result ?? 'error:تعذر فتح مثبت أندرويد';
    }
    return null;
  }
}
