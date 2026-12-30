import 'dart:async';
import 'dart:convert';
import 'dart:io';

import 'package:firebase_core/firebase_core.dart';
import 'package:firebase_messaging/firebase_messaging.dart';
import 'package:flet/flet.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';

import 'firebase_options.dart';

@pragma('vm:entry-point')
Future<void> shahinPushBackgroundHandler(RemoteMessage message) async {
  if (!Platform.isAndroid) return;
  if (firebaseOptions.apiKey.isEmpty) return;
  await Firebase.initializeApp(options: firebaseOptions);
}

class ShahinPushControl extends StatefulWidget {
  final Control? parent;
  final Control control;
  final FletControlBackend backend;

  const ShahinPushControl({
    super.key,
    required this.parent,
    required this.control,
    required this.backend,
  });

  @override
  State<ShahinPushControl> createState() => _ShahinPushControlState();
}

class _ShahinPushControlState extends State<ShahinPushControl> {
  StreamSubscription<String>? _tokenSub;
  StreamSubscription<RemoteMessage>? _messageSub;
  StreamSubscription<RemoteMessage>? _openedSub;

  @override
  void initState() {
    super.initState();
    widget.control.onRemove.clear();
    widget.control.onRemove.add(_onRemove);
    widget.backend.subscribeMethods(widget.control.id, (methodName, args) async => null);
    _init();
  }

  void _onRemove() {
    widget.backend.unsubscribeMethods(widget.control.id);
  }

  void _emitToken(String token) {
    widget.backend.triggerControlEvent(widget.control.id, "token", token);
  }

  void _emitOpened(String payload) {
    widget.backend.triggerControlEvent(widget.control.id, "opened", payload);
  }

  Future<void> _init() async {
    if (!Platform.isAndroid) return;
    if (firebaseOptions.apiKey.isEmpty || firebaseOptions.appId.isEmpty) {
      debugPrint('ShahinPush: Firebase options are empty; FCM disabled.');
      return;
    }
    try {
      await Firebase.initializeApp(options: firebaseOptions);
      FirebaseMessaging.onBackgroundMessage(shahinPushBackgroundHandler);
      final messaging = FirebaseMessaging.instance;
      await messaging.requestPermission(alert: true, badge: true, sound: true);
      final token = await messaging.getToken();
      if (token != null && token.isNotEmpty) _emitToken(token);
      _tokenSub = messaging.onTokenRefresh.listen(_emitToken);
      _messageSub = FirebaseMessaging.onMessage.listen((message) {
        widget.backend.triggerControlEvent(widget.control.id, "message", jsonEncode(message.data));
      });
      _openedSub = FirebaseMessaging.onMessageOpenedApp.listen((message) {
        _emitOpened(jsonEncode(message.data));
      });
      final initial = await messaging.getInitialMessage();
      if (initial != null) {
        _emitOpened(jsonEncode(initial.data));
      }
    } catch (error) {
      debugPrint('ShahinPush init error: $error');
    }
  }

  @override
  void dispose() {
    _tokenSub?.cancel();
    _messageSub?.cancel();
    _openedSub?.cancel();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => const SizedBox.shrink();
}
