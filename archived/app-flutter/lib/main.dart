import 'package:flutter/material.dart';
import 'services/api_service.dart';
import 'screens/login_screen.dart';
import 'screens/dashboard_screen.dart';

void main() {
  runApp(const SocApp());
}

class SocApp extends StatelessWidget {
  const SocApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'SOC V2.0',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        primarySwatch: Colors.indigo,
        useMaterial3: true,
      ),
      home: const InitScreen(),
    );
  }
}

class InitScreen extends StatefulWidget {
  const InitScreen({super.key});

  @override
  State<InitScreen> createState() => _InitScreenState();
}

class _InitScreenState extends State<InitScreen> {
  final _api = ApiService('http://192.168.2.30:8090');
  bool _checking = true;

  @override
  void initState() {
    super.initState();
    _checkLogin();
  }

  Future<void> _checkLogin() async {
    await _api.loadSaved();
    if (!mounted) return;
    setState(() => _checking = false);
    if (_api.isLoggedIn) {
      Navigator.of(context).pushReplacementNamed('/dashboard');
    }
  }

  @override
  Widget build(BuildContext context) {
    if (_checking) {
      return const Scaffold(body: Center(child: CircularProgressIndicator()));
    }
    return LoginScreen(api: _api);
  }
}

class AppRouter extends StatelessWidget {
  final ApiService api;

  const AppRouter({super.key, required this.api});

  @override
  Widget build(BuildContext context) {
    return Navigator(
      initialRoute: '/login',
      onGenerateRoute: (settings) {
        switch (settings.name) {
          case '/login':
            return MaterialPageRoute(builder: (_) => LoginScreen(api: api));
          case '/dashboard':
            return MaterialPageRoute(builder: (_) => DashboardScreen(api: api));
          default:
            return MaterialPageRoute(builder: (_) => LoginScreen(api: api));
        }
      },
    );
  }
}
