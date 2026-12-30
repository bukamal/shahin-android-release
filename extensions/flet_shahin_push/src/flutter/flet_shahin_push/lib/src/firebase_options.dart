import 'package:firebase_core/firebase_core.dart';

// Fill these values from your own Firebase Android app (google-services.json)
// before building to activate background FCM push. Leaving them empty keeps
// the app working normally with in-app and Telegram notifications only.
const FirebaseOptions firebaseOptions = FirebaseOptions(
  apiKey: String.fromEnvironment('SHAHIN_FIREBASE_API_KEY'),
  appId: String.fromEnvironment('SHAHIN_FIREBASE_APP_ID'),
  messagingSenderId: String.fromEnvironment('SHAHIN_FIREBASE_SENDER_ID'),
  projectId: String.fromEnvironment('SHAHIN_FIREBASE_PROJECT_ID'),
  storageBucket: String.fromEnvironment('SHAHIN_FIREBASE_STORAGE_BUCKET'),
);
