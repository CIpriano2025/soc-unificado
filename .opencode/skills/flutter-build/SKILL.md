---
name: flutter-build
description: Use when building the Flutter/Dart app for SOC V2.0 mobile. Covers project setup, dependency management, build commands, and APK generation.
---

# Flutter Build — SOC V2.0 App Mobile

## Project Location
`D:\BKP\SOC FINAL GLM52\app-flutter\`

## Setup
```bash
cd app-flutter
flutter pub get
```

## Build Commands
```bash
# Debug (desktop)
flutter run -d windows

# APK release
flutter build apk --release

# Android bundle
flutter build appbundle --release

# Analyze
flutter analyze
```

## Dependencies
- `http` — API calls to Core API
- `provider` — State management
- `shared_preferences` — Local token storage

## App Structure
```
app-flutter/
├── lib/
│   ├── main.dart
│   ├── models/        ← Alert, Host (match CONTRACTS.md)
│   ├── services/      ← api_service.dart (JWT Bearer)
│   ├── screens/       ← login, dashboard, alert_detail
│   └── widgets/       ← reutilizáveis
└── test/
```

## API Contract
- Auth: JWT Bearer (`SOC_API_KEY`)
- GET  `/api/v1/alerts?status=new`
- POST `/api/v1/alerts/{id}/action`

## Safety Rules
1. NUNCA hardcodar `SOC_API_KEY` no código Flutter
2. NUNCA expor IP interno do servidor em builds release
3. Toda request deve ter timeout (mínimo 10s)
4. Erros de rede devem ser tratados com try/catch e feedback ao usuário
