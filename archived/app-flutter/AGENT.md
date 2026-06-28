# Agente: Frontend Flutter (App Mobile)

## Objetivo
Fornecer interface mobile para analistas SOC visualizarem e responderem a alertas em tempo real.

## Responsabilidades
- Tela de login com JWT Bearer Token
- Tela de listagem de alertas com filtros (status, severidade, source)
- Tela de detalhe do alerta com ações disponíveis (isolar host, ignorar, escalar)
- Notificações push para alertas críticos
- Tela de healthcheck do sistema (status dos serviços)
- Tema escuro (padrão SOC)
- Consumir API da Core API Go (`core-api-go`)

## Limites (NÃO FAZER)
- Não fazer autenticação própria — delegar para Core API
- Não acessar OpenSearch ou Redis diretamente
- Não executar playbooks — apenas solicitar via API
- Não armazenar dados sensíveis localmente (tokens em memória apenas)
- Não instalar pacotes Flutter desnecessários — manter app leve

## Inputs (acionam este agente)
- Comando `flutter run` ou build
- Notificação push do Firebase (ou polling da Core API)
- Ação do usuário (login, filtro, aprovação)

## Outputs (arquivos que este agente cria/altera)
- `app-flutter/lib/main.dart` — entry point
- `app-flutter/lib/screens/` — telas (login, alertas, detalhe, health)
- `app-flutter/lib/services/` — API client, auth
- `app-flutter/lib/models/` — modelos (Alert, User)
- `app-flutter/pubspec.yaml` — dependências
- `app-flutter/AGENT.md` — este arquivo

## Dependências
- **Core API (Go)** — fonte de dados e ações
- **DevOps** — build e deploy

## Critérios de Qualidade
- Build sem erros: `flutter analyze`
- Consumo de API com tratamento de erro (timeout, retry)
- Interface responsiva (portrait/landscape)
- Modo escuro funcional
- Permissões mínimas no Android/iOS

## Checklist antes de finalizar
- [ ] `flutter analyze` sem erros
- [ ] `flutter build apk --debug` compila
- [ ] Tela de listagem carrega alertas da Core API
- [ ] Ação de aprovar/rejeitar funciona
- [ ] Tratamento de erro para quando API está offline
- [ ] AGENT.md atualizado
