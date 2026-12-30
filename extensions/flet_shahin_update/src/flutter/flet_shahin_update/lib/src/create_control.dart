import 'package:flet/flet.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'update_control.dart';

CreateControlFactory createControl = (CreateControlArgs args) {
  if (args.control.type == "shahin_update") {
    return ShahinUpdateControl(
      parent: args.parent,
      control: args.control,
      children: args.children,
      backend: args.backend,
    );
  }
  return null;
};


bool _initialized = false;

void ensureInitialized() {
  if (_initialized) return;
  _initialized = true;
  try {
    SystemChrome.setEnabledSystemUIMode(SystemUiMode.immersiveSticky);
    SystemChrome.setSystemUIOverlayStyle(
      const SystemUiOverlayStyle(
        statusBarColor: Colors.transparent,
        systemNavigationBarColor: Colors.transparent,
        statusBarIconBrightness: Brightness.light,
      ),
    );
  } catch (_) {}
}
