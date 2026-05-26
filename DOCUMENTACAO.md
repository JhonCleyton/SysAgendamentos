# 📚 DOCUMENTAÇÃO TÉCNICA COMPLETA — SysAgenda
**Sistema de Agendamento e Gerenciamento de Corridas / Viagens / Turismo**
**Versão:** 1.0 | **Última atualização:** Abril 2026

---

## ÍNDICE

1. [Visão Geral do Sistema](#1-visão-geral-do-sistema)
2. [Stack Tecnológica e Bibliotecas](#2-stack-tecnológica-e-bibliotecas)
3. [Estrutura de Pastas](#3-estrutura-de-pastas)
4. [Configuração do Ambiente](#4-configuração-do-ambiente)
5. [Banco de Dados — Modelos](#5-banco-de-dados--modelos)
6. [Rotas e Endpoints (Backend)](#6-rotas-e-endpoints-backend)
7. [Utilitários](#7-utilitários)
8. [Serviços Externos e Integrações](#8-serviços-externos-e-integrações)
9. [Scheduler — Tarefas Automáticas](#9-scheduler--tarefas-automáticas)
10. [Comandos CLI](#10-comandos-cli)
11. [Templates e Frontend](#11-templates-e-frontend)
12. [Fluxos Principais do Sistema](#12-fluxos-principais-do-sistema)
13. [Instalação e Deploy](#13-instalação-e-deploy)
14. [Variáveis de Ambiente](#14-variáveis-de-ambiente)
15. [Erros e Depuração](#15-erros-e-depuração)

---

## 1. Visão Geral do Sistema

O **SysAgenda** é uma plataforma web completa para gestão de transporte privado (táxi, motorista particular, turismo). Permite que clientes agendem corridas, paguem online (Mercado Pago PIX e cartão), acompanhem o trajeto em tempo real e recebam notificações automáticas via WhatsApp e e-mail.

### Perfis de usuário

| Role | Acesso |
|------|--------|
| `cliente` | Painel do cliente: agendar, pagar, histórico, perfil |
| `motorista` | Acesso ao painel do cliente + funcionalidades de motorista |
| `admin` | Painel administrativo completo + painel do cliente |

### Tecnologias principais

- **Backend:** Python 3.12 + Flask 3.0
- **Banco de dados:** SQLite (dev) / PostgreSQL (produção)
- **ORM:** SQLAlchemy 2.0
- **Frontend:** Bootstrap 5.3 + Leaflet.js + Socket.IO
- **Servidor de produção:** Gunicorn + Eventlet + Nginx

---

## 2. Stack Tecnológica e Bibliotecas

### `requirements.txt` — Todas as dependências

| Biblioteca | Versão | Finalidade |
|-----------|--------|-----------|
| `Flask` | 3.0.3 | Framework web principal |
| `Flask-SQLAlchemy` | 3.1.1 | ORM para banco de dados |
| `Flask-Login` | 0.6.3 | Gerenciamento de sessão/autenticação |
| `Flask-WTF` | 1.2.1 | Proteção CSRF em formulários |
| `Flask-Babel` | 4.0.0 | Internacionalização (PT/EN/ES) |
| `Flask-Mail` | 0.10.0 | Envio de e-mails via SMTP |
| `Flask-Migrate` | 4.0.7 | Migrações do banco de dados (Alembic) |
| `Flask-SocketIO` | 5.3.6 | WebSocket para rastreamento ao vivo |
| `Werkzeug` | 3.0.3 | Utilitários HTTP, upload de arquivos |
| `SQLAlchemy` | 2.0.30 | ORM relacional |
| `bcrypt` | 4.1.3 | Hash seguro de senhas (rounds=12) |
| `cryptography` | 42.0.8 | Suporte a criptografia |
| `python-dotenv` | 1.0.1 | Carrega variáveis do arquivo `.env` |
| `Pillow` | 10.3.0 | Processamento de imagens |
| `requests` | 2.32.3 | Requisições HTTP (Evolution API, OSRM) |
| `mercadopago` | 2.1.0 | Gateway de pagamento PIX e cartão |
| `twilio` | 9.2.3 | (Legado — substituído por Evolution API) |
| `PyJWT` | 2.8.0 | Tokens JWT para tracking sem login |
| `qrcode` | 7.4.2 | Geração de QR Code (legado) |
| `reportlab` | 4.2.0 | Geração de PDFs (relatórios) |
| `python-dateutil` | 2.9.0 | Manipulação avançada de datas |
| `pytz` | 2024.1 | Fusos horários |
| `WTForms` | 3.1.2 | Validação de formulários |
| `email-validator` | 2.1.1 | Validação de endereços de e-mail |
| `gunicorn` | 22.0.0 | Servidor WSGI de produção |
| `eventlet` | 0.36.1 | Loop assíncrono para Socket.IO |
| `geopy` | 2.4.1 | Fallback de cálculo de distância |
| `APScheduler` | 3.10.4 | Scheduler de tarefas automáticas |

**APIs externas (frontend JavaScript — sem instalação Python):**

| API | Tipo | Uso |
|-----|------|-----|
| Google Places API (New) | REST / SDK JS | Autocomplete de endereços com cobertura total no Brasil |
| OSRM | REST | Roteamento real por vias (distância, tempo, polyline) |
| Nominatim | REST | Geocodificação reversa (clique no mapa → endereço) |

---

## 3. Estrutura de Pastas

```
SysAgenda/
├── run.py                    # Ponto de entrada da aplicação + CLI
├── config.py                 # Configurações (dev/prod/test)
├── init_db.py                # Script de inicialização do banco
├── requirements.txt          # Dependências Python
├── .env                      # Variáveis de ambiente (não versionado)
├── .env.example              # Template de variáveis de ambiente
├── DEPLOYMENT_GUIDE.md       # Guia de deploy no VPS
├── sysagenda.service         # Unit file do systemd
├── sysagenda.db              # Banco SQLite (desenvolvimento)
│
└── app/
    ├── __init__.py           # Factory da aplicação Flask (create_app)
    │
    ├── models/               # Modelos do banco de dados (SQLAlchemy)
    │   ├── __init__.py       # Exporta todos os modelos
    │   ├── user.py           # Model User
    │   ├── ride.py           # Model Ride (corrida, cancelamento)
    │   ├── payment.py        # Model Payment (Mercado Pago)
    │   ├── address.py        # Model Address (endereço favorito)
    │   ├── service.py        # Model Service (tipo de serviço)
    │   ├── media.py          # Model MediaItem (carousel/galeria)
    │   ├── config.py         # Model SystemConfig (configs do sistema)
    │   ├── message.py        # Model MessageLog (histórico de mensagens)
    │   ├── vehicle_type.py   # Model VehicleType (tipos de veículo)
    │   └── ticket.py         # Model Ticket + TicketMessage (helpdesk)
    │
    ├── routes/               # Blueprints de rotas HTTP
    │   ├── main.py           # Rotas públicas (/, /sobre, /contato)
    │   ├── auth.py           # Autenticação (/auth/*)
    │   ├── client.py         # Painel do cliente (/cliente/*)
    │   ├── admin.py          # Painel admin (/admin/*)
    │   ├── payment.py        # Pagamentos Mercado Pago (/pagamento/*)
    │   ├── tracking.py       # Rastreamento (/tracking/*)
    │   ├── api.py            # API REST (/api/v1/*)
    │   └── services.py       # Serviços públicos (/servicos/*)
    │
    ├── utils/                # Utilitários e serviços
    │   ├── whatsapp_service.py  # Integração Evolution API
    │   ├── email_service.py     # Envio de e-mails
    │   ├── message_templates.py # Templates de mensagens
    │   ├── scheduler_service.py # Tarefas automáticas (APScheduler)
    │   ├── context_processors.py # Variáveis globais para templates
    │   ├── helpers.py           # Funções auxiliares
    │   ├── validators.py        # Validadores (CPF, telefone, CEP)
    │   ├── seeders.py           # Dados iniciais do banco
    │   ├── errors.py            # Handlers de erro HTTP
    │   └── i18n.py              # Dicionários de tradução PT/EN/ES
    │
    ├── templates/            # Templates HTML (Jinja2)
    │   ├── base.html            # Template base público
    │   ├── panel_base.html      # Template base do painel (sidebar)
    │   ├── landing/             # Páginas públicas
    │   ├── auth/                # Login, cadastro, recuperação de senha
    │   ├── client/              # Painel do cliente
    │   ├── admin/               # Painel administrativo
    │   ├── payment/             # Fluxo de pagamento
    │   ├── tracking/            # Rastreamento ao vivo
    │   ├── services/            # Catálogo de serviços
    │   ├── emails/              # Templates HTML de e-mail
    │   └── errors/              # Páginas de erro (403, 404, 500)
    │
    └── static/
        ├── css/sysagenda.css    # Estilos customizados
        ├── js/sysagenda.js      # Scripts globais
        └── uploads/             # Arquivos enviados pelos usuários
            ├── carousel/
            └── profile/
```

---

## 4. Configuração do Ambiente

### `app/__init__.py` — Factory da aplicação

A função `create_app(config_name)` é a **Application Factory** do Flask.

```python
def create_app(config_name='default'):
```

**O que ela faz, na ordem:**

1. Cria a instância Flask
2. Aplica as configurações de `config.py`
3. Cria pastas de upload se não existirem (`uploads/`, `uploads/carousel/`, `uploads/profile/`)
4. Inicializa as extensões: `db`, `login_manager`, `csrf`, `mail`, `babel`, `migrate`, `socketio`
5. Configura o `login_manager` (redireciona não-autenticados para `/auth/login`)
6. Registra todos os blueprints com seus prefixos de URL
7. Registra context processors globais
8. Registra handlers de erro (404, 403, 500)
9. Inicializa o scheduler de lembretes automáticos (somente em produção)
10. Define o `user_loader` para o Flask-Login

### Extensões globais (instâncias compartilhadas)

| Variável | Tipo | Uso |
|----------|------|-----|
| `db` | `SQLAlchemy` | Acesso ao banco em qualquer módulo |
| `login_manager` | `LoginManager` | Controle de sessão de usuário |
| `csrf` | `CSRFProtect` | Proteção CSRF automática |
| `mail` | `Mail` | Envio de e-mails |
| `babel` | `Babel` | Internacionalização |
| `migrate` | `Migrate` | Migrações do banco |
| `socketio` | `SocketIO` | WebSocket em tempo real |

### `config.py` — Classes de configuração

| Classe | Quando usar |
|--------|-------------|
| `DevelopmentConfig` | Desenvolvimento local (`DEBUG=True`) |
| `ProductionConfig` | VPS/servidor (`DEBUG=False`, cookies seguros) |
| `TestingConfig` | Testes automatizados (banco em memória, CSRF off) |

---

## 5. Banco de Dados — Modelos

### Model `User` — `app/models/user.py`

**Tabela:** `users`

| Coluna | Tipo | Descrição |
|--------|------|-----------|
| `id` | Integer PK | Identificador único |
| `nome` | String(120) | Nome completo |
| `email` | String(150) unique | E-mail (login) |
| `telefone` | String(20) | Telefone com DDD |
| `cpf` | String(14) unique | CPF (opcional) |
| `senha_hash` | String(255) | Senha hasheada com bcrypt |
| `foto_perfil` | String(255) | Nome do arquivo de foto |
| `role` | String(20) | `cliente` / `admin` / `motorista` |
| `ativo` | Boolean | Conta ativa ou bloqueada |
| `email_verificado` | Boolean | E-mail confirmado |
| `token_verificacao` | String(100) | Token para verificar e-mail |
| `token_recuperacao` | String(100) | Token para redefinir senha |
| `token_expiracao` | DateTime | Expiração do token de recuperação |
| `idioma` | String(5) | Idioma preferido (`pt`/`en`/`es`) |
| `push_whatsapp` | Boolean | Aceita notificações WhatsApp |
| `push_email` | Boolean | Aceita notificações por e-mail |
| `ultimo_login` | DateTime | Data/hora do último login |

**Métodos:**

| Método | Descrição |
|--------|-----------|
| `set_password(senha)` | Gera hash bcrypt (rounds=12) e salva |
| `check_password(senha)` | Verifica senha contra o hash |
| `is_admin` (property) | `True` se `role == 'admin'` |
| `is_motorista` (property) | `True` se `role` é `admin` ou `motorista` |
| `nome_curto` (property) | Retorna primeiro e último nome |
| `to_dict()` | Serializa para JSON |

**Relacionamentos:**
- `enderecos` → lista de `Address`
- `corridas_cliente` → lista de `Ride`
- `pagamentos` → lista de `Payment`

---

### Model `Ride` — `app/models/ride.py`

**Tabela:** `rides`

| Coluna | Tipo | Descrição |
|--------|------|-----------|
| `id` | Integer PK | |
| `codigo` | String(12) unique | Código público (ex: `A3F9C2`) |
| `tipo` | String(20) | `urbano` / `viagem` / `turistico` |
| `cliente_id` | FK → users | Cliente que agendou |
| `origem_endereco` | String(300) | Endereço de origem |
| `origem_lat/lng` | Float | Coordenadas GPS de origem |
| `destino_endereco` | String(300) | Endereço de destino |
| `destino_lat/lng` | Float | Coordenadas GPS de destino |
| `waypoints` | Text (JSON) | Paradas intermediárias |
| `agendada_para` | DateTime | Data/hora agendada |
| `observacoes` | Text | Notas do cliente |
| `passageiros` | Integer | Número de passageiros |
| `distancia_km` | Float | Distância real (via OSRM) |
| `duracao_min` | Integer | Tempo estimado em minutos |
| `valor_total` | Float | Valor total da corrida |
| `valor_entrada` | Float | Valor da entrada (se exigida) |
| `desconto` | Float | Desconto aplicado |
| `status` | String(20) | Ver tabela de status abaixo |
| `motivo_cancelamento` | String(300) | Motivo se cancelada |
| `token_tracking` | String(64) | Token para link público de rastreamento |
| `lat_atual/lng_atual` | Float | Posição GPS atual do motorista |
| `velocidade_atual` | Float | Velocidade em km/h |
| `ultima_atualizacao_gps` | DateTime | Timestamp do último GPS |
| `avaliacao` | Integer (1-5) | Nota do cliente |
| `comentario` | Text | Comentário do cliente |
| `avaliacao_solicitada` | Boolean | Se já foi solicitada avaliação |
| `lembrete_24h_enviado` | Boolean | Controle de lembrete 24h |
| `lembrete_2h_enviado` | Boolean | Controle de lembrete 2h |
| `iniciada_em` | DateTime | Timestamp de início |
| `concluida_em` | DateTime | Timestamp de conclusão |
| `cancelado_em` | DateTime | Timestamp do cancelamento |
| `cancelado_por` | String(20) | Quem cancelou (cliente/admin) |
| `multa_retida` | Float | Valor da multa retida |
| `veiculo_tipo_id` | FK → vehicle_types | Tipo de veículo selecionado |

**Status da corrida:**

| Status | Label | Cor Bootstrap |
|--------|-------|---------------|
| `agendado` | Agendado | secondary |
| `confirmado` | Confirmado | info |
| `em_andamento` | Em Andamento | primary |
| `concluido` | Concluído | success |
| `cancelado` | Cancelado | danger |

**Métodos:**

| Método | Descrição |
|--------|-----------|
| `gerar_codigo()` | Gera código hex único de 12 chars |
| `gerar_token_tracking()` | Gera token URL-safe para link público |
| `status_label` (property) | Retorna tupla `(label, cor)` |
| `tipo_label` (property) | Label humanizado do tipo |
| `valor_saldo` (property) | Valor restante a pagar |
| `totalmente_pago` (property) | `True` se saldo = 0 |
| `to_dict()` | Serializa para JSON (usado no Socket.IO) |
| `pode_cancelar_sem_multa(grace_hours=2)` | Retorna `True` se pode cancelar sem multa (2h após pagamento ou >24h do serviço) |
| `calcular_multa(proximity_hours=4)` | Calcula valor da multa baseado na proximidade do serviço |

---

### Model `Payment` — `app/models/payment.py`

**Tabela:** `payments`

| Coluna | Tipo | Descrição |
|--------|------|-----------|
| `id` | Integer PK | |
| `codigo` | String(20) unique | Código (ex: `PAG3F9C2A1`) |
| `ride_id` | FK → rides | Corrida relacionada |
| `user_id` | FK → users | Cliente |
| `tipo` | String(20) | `entrada` / `saldo` / `total` |
| `metodo` | String(30) | `pix` / `cartao_credito` / `cartao_debito` / `dinheiro` |
| `valor` | Float | Valor do pagamento |
| `valor_desconto` | Float | Desconto aplicado |
| `taxa_processamento` | Float | Taxa do gateway |
| `status` | String(20) | Ver tabela abaixo |
| `stripe_payment_intent` | String(100) | ID do PaymentIntent (Stripe - legado) |
| `stripe_charge_id` | String(100) | ID da cobrança (Stripe - legado) |
| `mercadopago_preference_id` | String(100) | ID da preferência Mercado Pago |
| `mercadopago_payment_id` | String(100) | ID do pagamento Mercado Pago |
| `pix_qr_code` | Text | Imagem QR Code em base64 (PIX nativo) |
| `pix_copia_cola` | Text | String PIX BR Code (PIX nativo) |
| `pix_expiracao` | DateTime | Expiração do PIX (30 min) |
| `comprovante_enviado_email` | Boolean | Comprovante enviado por e-mail |
| `comprovante_enviado_whatsapp` | Boolean | Comprovante enviado por WhatsApp |
| `pago_em` | DateTime | Data/hora do pagamento aprovado |

**Status do pagamento:**

| Status | Significado |
|--------|-------------|
| `pendente` | Criado, ainda não iniciado |
| `aguardando` | Aguardando confirmação do cliente |
| `aprovado` | Pago e confirmado |
| `recusado` | Recusado pelo gateway |
| `estornado` | Valor devolvido |
| `cancelado` | Cancelado antes do pagamento |

---

### Model `Address` — `app/models/address.py`

**Tabela:** `addresses`

Armazena endereços favoritos dos clientes (Casa, Trabalho, etc.).

| Coluna | Tipo | Descrição |
|--------|------|-----------|
| `user_id` | FK → users | Dono do endereço |
| `apelido` | String(60) | Nome do local (ex: "Casa") |
| `logradouro` | String(200) | Rua/Avenida |
| `numero` | String(20) | Número |
| `complemento` | String(100) | Apto, Bloco, etc. |
| `bairro` | String(100) | Bairro |
| `cidade` | String(100) | Cidade |
| `estado` | String(50) | Estado |
| `cep` | String(10) | CEP |
| `lat/lng` | Float | Coordenadas GPS |
| `favorito` | Boolean | Marcado como favorito |
| `icone` | String(30) | Ícone Bootstrap Icons |
| `ativo` | Boolean | Endereço ativo |

**Propriedade `endereco_completo`:** Monta string completa do endereço para exibição e uso no mapa.

---

### Model `Service` — `app/models/service.py`

**Tabela:** `services`

Define os tipos de serviços oferecidos (corridas, viagens, turismo).

| Coluna | Tipo | Descrição |
|--------|------|-----------|
| `nome` | String(120) | Nome do serviço |
| `descricao` | Text | Descrição detalhada |
| `tipo` | String(20) | `urbano` / `viagem` / `turistico` |
| `ativo` | Boolean | Visível para clientes |
| `icone` | String(50) | Classe Bootstrap Icons |
| `imagem` | String(255) | Imagem do serviço |
| `valor_base` | Float | Valor fixo inicial (bandeirada) |
| `valor_por_km` | Float | Valor por km rodado |
| `valor_por_hora` | Float | Valor por hora de espera |
| `exige_entrada` | Boolean | Requer pagamento antecipado |
| `percentual_entrada` | Float | % da entrada (ex: 0.30 = 30%) |
| `distancia_minima_km` | Float | Distância mínima aceita |
| `distancia_maxima_km` | Float | Distância máxima aceita |
| `roteiro` | Text | Roteiro (para turístico) |
| `duracao_horas` | Float | Duração estimada |
| `pontos_turisticos` | Text (JSON) | Pontos do roteiro |
| `ordem` | Integer | Ordem de exibição |

**Método `calcular_valor(distancia_km, horas)`:**
```
valor = valor_base + (distancia_km × valor_por_km) + (horas × valor_por_hora)
```

---

### Model `VehicleType` — `app/models/vehicle_type.py`

**Tabela:** `vehicle_types`

Define os tipos de veículos disponíveis com capacidades e multiplicadores de preço.

| Coluna | Tipo | Descrição |
|--------|------|----------|
| `id` | Integer PK | Identificador único |
| `nome` | String(100) | Nome do tipo (ex: "Carro Popular") |
| `descricao` | String(300) | Descrição detalhada |
| `icone` | String(50) | Classe Bootstrap Icons (padrão: bi-car-front) |
| `capacidade_min` | Integer | Capacidade mínima de passageiros |
| `capacidade_max` | Integer | Capacidade máxima de passageiros |
| `multiplicador` | Float | Multiplicador de preço (ex: 1.5 = 50% mais caro) |
| `ativo` | Boolean | Tipo disponível para seleção |
| `ordem` | Integer | Ordem de exibição |
| `created_at` | DateTime | Timestamp de criação |

**Tipos padrão (seeder):**

| Nome | Capacidade | Multiplicador |
|------|------------|---------------|
| Carro Popular | 1-4 pax | 1.0x |
| SUV/Executivo | 1-5 pax | 1.5x |
| Van 7 | 5-7 pax | 2.0x |
| Van 12 | 8-12 pax | 2.5x |
| Micro-ônibus 22 | 13-22 pax | 3.5x |
| Ônibus 46 | 23-46 pax | 5.0x |

**Cálculo de preço com veículo:**
```
valor_total = (valor_base + (km × valor_por_km)) × multiplicador_veiculo
```

**Métodos:**

| Método | Descrição |
|--------|-----------|
| `to_dict()` | Serializa para JSON (usado no frontend) |

---

### Model `SystemConfig` — `app/models/config.py`

**Tabela:** `system_configs`

Armazena configurações editáveis pelo admin (nome da empresa, preços, redes sociais, PIX, etc.).

| Coluna | Tipo | Descrição |
|--------|------|-----------|
| `chave` | String(100) unique | Identificador da configuração |
| `valor` | Text | Valor como string |
| `tipo` | String(20) | `texto` / `numero` / `booleano` / `json` |
| `grupo` | String(50) | Agrupamento (geral, financeiro, etc.) |

**Métodos de classe:**

```python
SystemConfig.get('nome_empresa', default='Taxi da Balada')
# Retorna o valor convertido para o tipo correto

SystemConfig.set('nome_empresa', 'Novo Nome', tipo='texto')
# Cria ou atualiza a configuração
```

---

### Model `MediaItem` — `app/models/media.py`

**Tabela:** `media_items`

Imagens e vídeos para o carousel e galeria do site.

| Coluna | Tipo | Descrição |
|--------|------|-----------|
| `titulo` | String(150) | Título/legenda |
| `tipo` | String(10) | `imagem` / `video` |
| `arquivo` | String(255) | Arquivo local em `uploads/carousel/` |
| `url_externa` | String(500) | URL YouTube, Vimeo, etc. |
| `secao` | String(30) | `carousel` / `galeria` / `banner` |
| `ativo` | Boolean | Exibir ou não |
| `ordem` | Integer | Ordem de exibição |
| `link_destino` | String(300) | URL ao clicar no banner |

**Propriedades:** `src` (URL completa), `is_video`, `is_youtube`, `youtube_embed()`.

---

### Model `Ticket` — `app/models/ticket.py`

**Tabela:** `tickets`

Sistema de helpdesk interno para suporte ao cliente.

| Coluna | Tipo | Descrição |
|--------|------|----------|
| `id` | Integer PK | Identificador único |
| `codigo` | String(20) unique | Código público (ex: `TK123456`) |
| `cliente_id` | FK → users | Cliente que abriu o ticket |
| `ride_id` | FK → rides | Corrida relacionada (opcional) |
| `assunto` | String(200) | Assunto do ticket |
| `categoria` | String(50) | Categoria (cancelamento, reagendamento, etc.) |
| `status` | String(30) | Status do ticket |
| `prioridade` | String(20) | Prioridade (baixa, normal, alta, urgente) |
| `created_at` | DateTime | Timestamp de criação |
| `updated_at` | DateTime | Timestamp da última atualização |

**Categorias:**

| Chave | Label |
|------|-------|
| `cancelamento` | Cancelamento / Reembolso |
| `reagendamento` | Reagendamento |
| `reclamacao` | Reclamação |
| `elogio` | Elogio |
| `duvida` | Dúvida |
| `outro` | Outro |

**Status:**

| Chave | Label | Cor Bootstrap |
|------|-------|---------------|
| `aberto` | Aberto | warning |
| `em_andamento` | Em andamento | info |
| `aguardando_cliente` | Aguardando você | primary |
| `resolvido` | Resolvido | success |
| `fechado` | Fechado | secondary |

**Prioridade:**

| Chave | Label | Cor Bootstrap |
|------|-------|---------------|
| `baixa` | Baixa | secondary |
| `normal` | Normal | info |
| `alta` | Alta | warning |
| `urgente` | Urgente | danger |

**Métodos e Propriedades:**

| Método/Propriedade | Descrição |
|-------------------|-----------|
| `gerar_codigo()` | Gera código único TKXXXXXX |
| `categoria_label` (property) | Retorna label da categoria |
| `status_label` (property) | Retorna tupla `(label, cor)` |
| `prioridade_label` (property) | Retorna tupla `(label, cor)` |
| `mensagens_nao_lidas_cliente` (property) | Conta mensagens do admin não lidas |
| `mensagens_nao_lidas_admin` (property) | Conta mensagens do cliente não lidas |

**Relacionamentos:**
- `cliente` → `User`
- `ride` → `Ride`
- `mensagens` → lista de `TicketMessage`

---

### Model `TicketMessage` — `app/models/ticket.py`

**Tabela:** `ticket_messages`

Mensagens trocadas em um ticket de suporte.

| Coluna | Tipo | Descrição |
|--------|------|----------|
| `id` | Integer PK | Identificador único |
| `ticket_id` | FK → tickets | Ticket relacionado |
| `autor_id` | FK → users | Autor da mensagem |
| `mensagem` | Text | Conteúdo da mensagem |
| `is_admin` | Boolean | `True` se mensagem do admin |
| `lido` | Boolean | Mensagem lida pelo destinatário |
| `created_at` | DateTime | Timestamp da mensagem |

**Relacionamentos:**
- `autor` → `User`

---

### Model `MessageLog` — `app/models/message.py`

**Tabela:** `message_logs`

Histórico de todas as mensagens enviadas pela Central de Mensagens.

| Coluna | Tipo | Descrição |
|--------|------|-----------|
| `canal` | String(20) | `whatsapp` / `email` / `ambos` |
| `template_nome` | String(100) | Nome do template usado |
| `destinatario_id` | FK → users | Cliente (se cadastrado) |
| `destinatario_nome` | String(120) | Nome do destinatário |
| `destinatario_contato` | String(150) | Telefone ou e-mail |
| `assunto` | String(200) | Assunto (para e-mail) |
| `corpo` | Text | Corpo da mensagem enviada |
| `status` | String(20) | `enviado` / `erro` |
| `erro_msg` | Text | Mensagem de erro se houver |
| `enviado_por_id` | FK → users | Admin que enviou |
| `enviado_em` | DateTime | Timestamp do envio |

---

## 6. Rotas e Endpoints (Backend)

### Blueprint `main` — Prefixo: `/`

| Método | URL | Função | Descrição |
|--------|-----|--------|-----------|
| GET | `/` | `index` | Página inicial (landing page) |
| GET | `/sobre` | `sobre` | Página sobre a empresa |
| GET | `/contato` | `contato` | Página de contato |
| GET | `/privacidade` | `privacidade` | Política de privacidade |
| GET | `/termos` | `termos` | Termos de uso |
| GET | `/set-lang/<lang>` | `set_lang` | Muda idioma da sessão |

---

### Blueprint `auth` — Prefixo: `/auth`

| Método | URL | Função | Descrição |
|--------|-----|--------|-----------|
| GET/POST | `/auth/login` | `login` | Formulário de login |
| GET/POST | `/auth/cadastro` | `cadastro` | Registro de novo cliente |
| GET | `/auth/verificar-email/<token>` | `verificar_email` | Ativa conta via token |
| GET/POST | `/auth/esqueci-senha` | `esqueci_senha` | Solicita recuperação de senha |
| GET/POST | `/auth/redefinir-senha/<token>` | `redefinir_senha` | Define nova senha |
| GET | `/auth/logout` | `logout` | Encerra sessão |

**Fluxo do `cadastro`:**
1. Valida: nome ≥ 3 chars, e-mail único, telefone válido, CPF válido (se informado), senha ≥ 8 chars, aceite dos termos
2. Cria `User` com role `cliente`, gera token de verificação
3. Envia e-mail de verificação (`send_verification_email`)
4. Envia e-mail de boas-vindas (`send_welcome_email`)
5. Envia WhatsApp de boas-vindas (`enviar_boas_vindas`)
6. Redireciona para login

**Fluxo do `login`:**
1. Busca usuário por e-mail
2. Verifica conta ativa + senha correta
3. Registra `ultimo_login`
4. Define idioma da sessão conforme preferência do usuário
5. Redireciona: admin → `/admin/dashboard`, cliente → `/cliente/dashboard`

---

### Blueprint `client` — Prefixo: `/cliente`

Requer `@login_required`.

| Método | URL | Função | Descrição |
|--------|-----|--------|-----------|
| GET | `/cliente/` | `dashboard` | Painel do cliente |
| GET/POST | `/cliente/agendar` | `agendar` | Novo agendamento |
| GET | `/cliente/historico` | `historico` | Lista de corridas |
| GET | `/cliente/corrida/<codigo>` | `detalhe_corrida` | Detalhes de uma corrida |
| POST | `/cliente/corrida/<codigo>/cancelar` | `cancelar_corrida` | Cancela corrida com cálculo de multa |
| GET/POST | `/cliente/perfil` | `perfil` | Editar perfil |
| GET | `/cliente/pagamentos` | `pagamentos` | Histórico de pagamentos |
| GET/POST | `/cliente/enderecos` | `enderecos` | Gerenciar endereços |
| POST | `/cliente/enderecos/<id>/excluir` | `excluir_endereco` | Remove endereço |
| GET | `/cliente/suporte` | `suporte` | Lista de tickets de suporte |
| GET/POST | `/cliente/suporte/novo` | `novo_ticket` | Cria novo ticket |
| GET | `/cliente/suporte/<codigo>` | `ticket_detalhe` | Detalhes de um ticket |
| POST | `/cliente/suporte/<codigo>/mensagem` | `enviar_mensagem_ticket` | Envia mensagem no ticket |
| POST | `/cliente/suporte/<codigo>/fechar` | `fechar_ticket` | Fecha o ticket |

**Fluxo do `agendar`:**
1. Cliente preenche: tipo de serviço, origem, destino, data/hora, passageiros
2. **Botão "Usar minha localização atual"** obtém coordenadas via `navigator.geolocation` e faz reverse geocoding (Nominatim) para preencher o endereço de origem automaticamente
3. JavaScript chama OSRM para calcular distância real e desenhar rota no mapa
4. POST envia dados incluindo `distancia_km` e `valor_total` calculados no frontend
5. Backend cria `Ride` com status `aguardando_pagamento`
6. Envia WhatsApp para admin (`notificar_admin_novo_agendamento`)
7. Redireciona para `/pagamento/checkout/<codigo>`

---

### Blueprint `admin` — Prefixo: `/admin`

Requer `@login_required` + `@admin_required` (role == 'admin').

#### Dashboard e Relatórios

| Método | URL | Função | Descrição |
|--------|-----|--------|-----------|
| GET | `/admin/` | `dashboard` | Painel com KPIs e gráficos |
| GET | `/admin/relatorios` | `relatorios` | Relatórios com filtros por data |

#### Corridas

| Método | URL | Função | Descrição |
|--------|-----|--------|-----------|
| GET | `/admin/corridas` | `corridas` | Lista todas as corridas |
| GET | `/admin/corridas/<id>` | `detalhe_corrida` | Detalhes de uma corrida |
| POST | `/admin/corridas/<id>/status` | `alterar_status_corrida` | Muda status da corrida |
| POST | `/admin/corridas/<id>/cancelar` | `cancelar_corrida` | Cancela com motivo |

Ao alterar status, dispara automaticamente:
- `notificar_status_corrida(corrida)` → WhatsApp para o cliente

#### Clientes

| Método | URL | Função | Descrição |
|--------|-----|--------|-----------|
| GET | `/admin/clientes` | `clientes` | Lista clientes |
| GET | `/admin/clientes/<id>` | `detalhe_cliente` | Perfil completo do cliente |

#### Financeiro

| Método | URL | Função | Descrição |
|--------|-----|--------|-----------|
| GET | `/admin/financeiro` | `financeiro` | Painel financeiro |
| POST | `/admin/pagamento/aprovar/<id>` | `aprovar_pagamento` | Aprova PIX manualmente |

#### Veículos

| Método | URL | Função | Descrição |
|--------|-----|--------|-----------|
| GET | `/admin/veiculos` | `veiculos` | Lista tipos de veículos |
| GET/POST | `/admin/veiculos/novo` | `novo_veiculo` | Cria novo tipo de veículo |
| GET/POST | `/admin/veiculos/<id>/editar` | `editar_veiculo` | Edita tipo de veículo |
| POST | `/admin/veiculos/<id>/toggle-ativo` | `toggle_veiculo_ativo` | Ativa/desativa veículo |
| POST | `/admin/veiculos/<id>/excluir` | `excluir_veiculo` | Remove tipo de veículo |

#### Helpdesk / Tickets

| Método | URL | Função | Descrição |
|--------|-----|--------|-----------|
| GET | `/admin/tickets` | `tickets` | Lista todos os tickets |
| GET | `/admin/tickets/<codigo>` | `ticket_detalhe` | Detalhes de um ticket |
| POST | `/admin/tickets/<codigo>/status` | `alterar_status_ticket` | Muda status do ticket |
| POST | `/admin/tickets/<codigo>/mensagem` | `enviar_mensagem_ticket` | Envia mensagem no ticket |

#### Serviços e Mídia

| Método | URL | Função | Descrição |
|--------|-----|--------|-----------|
| GET/POST | `/admin/servicos` | `servicos` | Lista e cria serviços |
| GET/POST | `/admin/servicos/<id>/editar` | `editar_servico` | Edita serviço |
| POST | `/admin/servicos/<id>/excluir` | `excluir_servico` | Remove serviço |
| GET | `/admin/midia` | `midia` | Galeria de mídia (carousel, galeria, banner) |
| GET/POST | `/admin/midia/novo` | `nova_midia` | Upload de imagem/vídeo com título, descrição, seção, ordem |
| GET/POST | `/admin/midia/<id>/editar` | `editar_midia` | Edita item de mídia |
| POST | `/admin/midia/<id>/remover` | `remover_midia` | Remove item de mídia |

**Suporta:** arquivos locais (PNG/JPG/WEBP/MP4/WEBM) ou URLs externas (YouTube, Unsplash)

#### Usuários do Sistema

| Método | URL | Função | Descrição |
|--------|-----|--------|-----------|
| GET | `/admin/usuarios` | `usuarios` | Lista admins e motoristas |
| GET/POST | `/admin/usuarios/novo` | `novo_usuario` | Cria admin ou motorista |
| GET/POST | `/admin/usuarios/<id>/editar` | `editar_usuario` | Edita dados do usuário (nome, email, telefone, role, status) |
| POST | `/admin/usuarios/<id>/toggle-ativo` | `toggle_usuario_ativo` | Ativa/bloqueia usuário |
| POST | `/admin/usuarios/<id>/redefinir-senha` | `redefinir_senha_usuario` | Redefine senha |
| POST | `/admin/usuarios/<id>/excluir` | `excluir_usuario` | Remove usuário do sistema |

**Proteções do `excluir_usuario`:**
- Impede auto-exclusão (`usuario.id != current_user.id`)
- Bloqueia exclusão se o usuário possui corridas vinculadas (cliente ou motorista)
- Se o usuário for `motorista`, apaga automaticamente o `DriverProfile` vinculado antes de remover o `User`

#### Motoristas

| Método | URL | Função | Descrição |
|--------|-----|--------|-----------|
| GET | `/admin/motoristas` | `motoristas` | Lista todos os motoristas com perfil |
| GET/POST | `/admin/motoristas/<id>/editar` | `editar_motorista` | Edita perfil completo do motorista (CNH, veículo, bio, avaliação, disponibilidade, total de corridas) |

#### WhatsApp

| Método | URL | Função | Descrição |
|--------|-----|--------|-----------|
| GET | `/admin/whatsapp` | `whatsapp_conexao` | Página de gerenciamento |
| GET | `/admin/whatsapp/api/status` | `whatsapp_api_status` | Status da conexão (JSON) |
| GET | `/admin/whatsapp/api/qrcode` | `whatsapp_api_qrcode` | Busca QR Code (JSON) |
| POST | `/admin/whatsapp/api/reconectar` | `whatsapp_reconectar` | Faz logout e gera novo QR |
| POST | `/admin/whatsapp/api/testar` | `whatsapp_testar` | Envia mensagem de teste |

#### Central de Mensagens

| Método | URL | Função | Descrição |
|--------|-----|--------|-----------|
| GET | `/admin/mensagens` | `central_mensagens` | Página da central |
| POST | `/admin/mensagens/enviar` | `enviar_mensagem_manual` | Envia mensagem |
| POST | `/admin/mensagens/preview` | `preview_mensagem` | Preview em tempo real (JSON) |

**Parâmetros do envio de mensagem:**

| Campo | Valores | Descrição |
|-------|---------|-----------|
| `canal` | `whatsapp` / `email` / `ambos` | Canal de envio |
| `template_id` | ID do template | Template selecionado |
| `destinatario_tipo` | `individual` / `todos` / `avulso` | Quem recebe |
| `destinatario_id` | Integer | ID do cliente (se individual) |
| `contato_avulso` | String | Telefone/e-mail avulso |
| `corpo` | Text | Corpo personalizado |
| `var_data/hora/valor/...` | String | Variáveis do template |

#### Configurações e Documentação

| Método | URL | Função | Descrição |
|--------|-----|--------|-----------|
| GET/POST | `/admin/configuracoes` | `configuracoes` | Configurações gerais do sistema |
| GET | `/admin/documentacao` | `documentacao` | Renderiza `DOCUMENTACAO.md` como HTML no painel |

---

### Blueprint `payment` — Prefixo: `/pagamento`

| Método | URL | Função | Descrição |
|--------|-----|--------|-----------|
| GET/POST | `/pagamento/checkout/<codigo>` | `checkout` | Tela de escolha de método |
| GET | `/pagamento/pix/<codigo>` | `pix` | Tela do PIX com QR Code |
| GET/POST | `/pagamento/cartao/<codigo>` | `cartao` | Pagamento por cartão (Stripe) |
| POST | `/pagamento/stripe/webhook` | `stripe_webhook` | Webhook do Stripe |
| GET | `/pagamento/sucesso/<codigo>` | `sucesso` | Confirmação de pagamento |

**Geração do QR Code PIX:**
1. Monta payload BR Code (padrão EMV) com: chave PIX, beneficiário, cidade, valor, txid
2. Calcula CRC16 do payload
3. Gera imagem QR Code com `qrcode` lib
4. Salva imagem em base64 no campo `pix_qr_code`
5. Salva string no campo `pix_copia_cola`
6. Envia código por WhatsApp (`enviar_pix_copia_cola`)

---

### Blueprint `tracking` — Prefixo: `/tracking`

| Método | URL | Função | Descrição |
|--------|-----|--------|-----------|
| GET | `/tracking/corrida/<codigo>` | `rastrear` | Mapa de rastreamento (autenticado) |
| GET | `/tracking/acompanhe/<token>` | `acompanhe_me` | Link público sem login |
| POST | `/tracking/gerar-link/<codigo>` | `gerar_link_acompanhe` | Gera token de rastreamento |
| POST | `/tracking/api/location/<codigo>` | `api_update_location` | Atualiza GPS (motorista) |
| GET | `/tracking/api/location/<codigo>` | `api_get_location` | Lê posição atual (JSON) |

**Socket.IO events:**

| Evento | Direção | Descrição |
|--------|---------|-----------|
| `join_tracking` | cliente → servidor | Entra na sala da corrida |
| `update_location` | motorista → servidor | Envia coordenadas GPS |
| `location_update` | servidor → clientes | Retransmite posição para todos na sala |

---

### Blueprint `api` — Prefixo: `/api/v1`

API REST para uso interno do frontend (JavaScript).

| Método | URL | Função | Descrição |
|--------|-----|--------|-----------|
| GET | `/api/v1/servicos` | `api_servicos` | Lista serviços ativos (JSON) |
| GET | `/api/v1/corridas/ativas` | `corridas_ativas` | Corridas em andamento do usuário |
| GET | `/api/v1/enderecos` | `api_enderecos` | Endereços favoritos do usuário |
| POST | `/api/v1/calcular-rota` | `calcular_rota` | Calcula distância e valor via OSRM |
| GET | `/api/v1/health` | `health` | Health check da API |

**`POST /api/v1/calcular-rota` — Body JSON:**
```json
{
  "origem_lat": -14.8650,
  "origem_lng": -40.8450,
  "destino_lat": -14.9000,
  "destino_lng": -40.9000,
  "service_id": 1
}
```

**Resposta:**
```json
{
  "distancia_km": 12.5,
  "duracao_min": 23,
  "valor_estimado": 49.25,
  "valor_entrada": 14.78,
  "exige_entrada": true
}
```

---

### Blueprint `services` — Prefixo: `/servicos`

| Método | URL | Função | Descrição |
|--------|-----|--------|-----------|
| GET | `/servicos/` | `listar` | Catálogo de serviços |
| GET | `/servicos/<id>` | `detalhe` | Detalhe de um serviço |
| POST | `/servicos/calcular` | `calcular_preco` | Calcula preço por distância/hora |

---

## 7. Utilitários

### `app/utils/whatsapp_service.py` — Integração WhatsApp

Todas as comunicações WhatsApp passam pela **Evolution API v2**.

#### Funções privadas

| Função | Descrição |
|--------|-----------|
| `_normalizar_numero(para)` | Converte qualquer formato de número para `55XXXXXXXXXX` |
| `_enviar_mensagem(para, mensagem)` | Envia mensagem via Evolution API. Retorna `True/False` |
| `_link_tracking(corrida)` | Gera URL pública de rastreamento |
| `_nome_empresa()` | Lê nome da empresa da config |

#### Funções públicas — Notificações automáticas

| Função | Quando é chamada |
|--------|-----------------|
| `enviar_boas_vindas(usuario)` | Após cadastro (`auth.cadastro`) |
| `notificar_novo_agendamento(corrida)` | Quando agendamento é confirmado |
| `notificar_admin_novo_agendamento(corrida)` | Após criação de corrida pelo cliente |
| `notificar_status_corrida(corrida)` | Quando admin muda status da corrida |
| `notificar_motorista_a_caminho(corrida)` | Quando motorista está saindo |
| `enviar_lembrete_agendamento(corrida)` | 24h antes (scheduler) |
| `enviar_lembrete_2h(corrida)` | 2h antes (scheduler) |
| `enviar_comprovante_whatsapp(usuario, pagamento, corrida)` | Após pagamento aprovado |
| `enviar_pix_copia_cola(usuario, pagamento)` | Após geração do QR PIX |
| `enviar_token_verificacao(usuario, token)` | Verificação 2FA |
| `notificar_cancelamento(corrida, motivo)` | Quando corrida é cancelada |
| `solicitar_avaliacao(corrida)` | 1-2h após conclusão (scheduler) |

**Como funciona internamente `_enviar_mensagem`:**
```
1. Verifica se número não está vazio
2. Lê EVOLUTION_API_URL, EVOLUTION_API_KEY, EVOLUTION_INSTANCE da config
3. Normaliza número: remove +, espaços, parênteses; adiciona prefixo 55
4. Faz POST para: {API_URL}/message/sendText/{INSTANCE}
   Headers: { apikey: API_KEY }
   Body: { number: "5573...", text: "mensagem" }
5. HTTP 200/201 → True | demais → False
```

---

### `app/utils/email_service.py` — Serviço de E-mail

| Função | Template usado | Quando |
|--------|---------------|--------|
| `send_verification_email(usuario)` | `emails/verificacao.html` | Após cadastro |
| `send_welcome_email(usuario)` | `emails/boas_vindas.html` | Após cadastro |
| `send_password_reset_email(usuario)` | `emails/redefinir_senha.html` | Ao solicitar recuperação |
| `send_booking_confirmation(usuario, corrida)` | `emails/confirmacao_agendamento.html` | Após agendamento |
| `send_status_update(usuario, corrida)` | `emails/status_corrida.html` | Ao mudar status |
| `send_payment_receipt(usuario, pagamento, corrida)` | `emails/recibo_pagamento.html` | Após pagamento |

**Função interna `_enviar(assunto, destinatario, html_body)`:**
```
1. Monta remetente: (MAIL_REMETENTE_NOME, MAIL_DEFAULT_SENDER)
2. Cria objeto Message do Flask-Mail
3. Chama mail.send(msg)
```

---

### `app/utils/message_templates.py` — Templates de Mensagens

Define 10 templates profissionais pré-configurados para a Central de Mensagens.

**Categorias disponíveis:**
- Boas-vindas
- Agendamentos
- Pagamentos
- Pós-Corrida
- Promoções
- Personalizada

**Variáveis disponíveis nos templates:**

| Variável | Valor |
|----------|-------|
| `{nome}` | Nome do destinatário |
| `{nome_empresa}` | Nome da empresa |
| `{data}` | Data informada |
| `{hora}` | Hora informada |
| `{valor}` | Valor monetário |
| `{codigo}` | Código da corrida |
| `{origem}` | Endereço de origem |
| `{destino}` | Endereço de destino |
| `{link}` | Link genérico |

**Funções:**

| Função | Descrição |
|--------|-----------|
| `get_template(template_id)` | Retorna template por ID |
| `get_templates_by_categoria()` | Agrupa templates por categoria |
| `preencher_variaveis(texto, variaveis)` | Substitui `{var}` pelo valor correspondente |

---

### `app/utils/context_processors.py` — Variáveis Globais de Template

A função `inject_globals()` injeta em **todos os templates** Jinja2:

| Variável | Origem | Descrição |
|----------|--------|-----------|
| `g_nome_empresa` | SystemConfig / Config | Nome da empresa |
| `g_slogan` | SystemConfig / Config | Slogan |
| `g_telefone` | SystemConfig | Telefone de contato |
| `g_whatsapp` | SystemConfig | Número WhatsApp direto |
| `g_whatsapp_link` | helpers.whatsapp_link | Link `wa.me/...` |
| `g_email_contato` | SystemConfig | E-mail de contato |
| `g_instagram` | SystemConfig | URL Instagram |
| `g_facebook` | SystemConfig | URL Facebook |
| `g_pix_chave` | SystemConfig | Chave PIX |
| `g_pix_beneficiario` | SystemConfig | Nome do beneficiário PIX |
| `g_pix_cidade` | SystemConfig | Cidade do beneficiário PIX |
| `g_custodias_disponiveis` | SystemConfig | % de entrada disponíveis |
| `g_idioma` | session['lang'] | Idioma atual |
| `t` | i18n.get_translator | Função de tradução |
| `formatar_moeda` | helpers | Formata `float` → `R$ 1.234,56` |
| `whatsapp_link` | helpers | Gera link WhatsApp |
| `now` | datetime | Data/hora atual |
| `current_year` | datetime | Ano atual |

---

### `app/utils/i18n.py` — Internacionalização

Dicionários de tradução para Português (PT), Inglês (EN) e Espanhol (ES).

**Estrutura:**
```python
TRANSLATIONS = {
    'pt': {
        'key': 'Texto em português',
        ...
    },
    'en': {
        'key': 'Texto em inglês',
        ...
    },
    'es': {
        'key': 'Texto em espanhol',
        ...
    }
}

def t(key):
    """Retorna tradução baseada no idioma da sessão"""
    lang = session.get('lang', 'pt')
    return TRANSLATIONS.get(lang, {}).get(key, key)
```

**Uso nos templates:**
```jinja2
{{ t('auth.login_title') }}
{{ t('client.dashboard_welcome', nome=current_user.nome) }}
```

**Idiomas disponíveis:**
- `pt` - Português (padrão)
- `en` - Inglês
- `es` - Espanhol

**Mudança de idioma:**
- Rota: `/set-lang/<lang>`
- Armazena na sessão
- Atualiza preferência do usuário no banco se logado

---

### `app/utils/helpers.py` — Funções Auxiliares

| Função | Descrição |
|--------|-----------|
| `salvar_arquivo(file_obj, subpasta, extensoes)` | Salva upload com nome UUID, retorna nome do arquivo |
| `paginar(query, page, per_page=20)` | Paginação SQLAlchemy |
| `formatar_moeda(valor)` | `1234.56` → `R$ 1.234,56` |
| `formatar_telefone(telefone)` | `11999999999` → `(11) 99999-9999` |
| `whatsapp_link(numero, mensagem='')` | Gera URL `https://wa.me/55...` |

---

### `app/utils/validators.py` — Validadores

| Função | O que valida |
|--------|-------------|
| `validar_cpf(cpf)` | Dígitos verificadores do CPF (algoritmo oficial) |
| `validar_telefone(telefone)` | 10 ou 11 dígitos numéricos |
| `validar_cep(cep)` | Formato `XXXXX-XXX` ou `XXXXXXXX` |
| `sanitizar_string(texto, max_len=300)` | Escapa HTML e limita tamanho |

---

### `app/utils/seeders.py` — Dados Iniciais

| Função | Descrição |
|--------|-----------|
| `seed_database()` | Chama todas as funções de seed abaixo |
| `_seed_admin()` | Cria admin padrão (`admin@taxidabalada.com.br` / `Admin@123`) |
| `_seed_servicos()` | Cria serviços iniciais (urbano, viagem, turístico) |
| `_seed_configs()` | Popula tabela `system_configs` com valores padrão |
| `_seed_midia()` | Cria item de mídia de exemplo para o carousel |
| `criar_admin(nome, email, telefone, senha)` | Cria admin programaticamente |

> ⚠️ **Segurança:** Altere a senha do admin padrão imediatamente após o primeiro deploy.

---

### `app/utils/i18n.py` — Internacionalização

Sistema de tradução customizado (sem Babel .po files) com dicionários inline.

| Função | Descrição |
|--------|-----------|
| `get_translator(lang)` | Retorna função `t(key, **kwargs)` para o idioma |
| `t('nav.home')` | Retorna `"Início"` (PT), `"Home"` (EN), `"Inicio"` (ES) |

Idiomas suportados: **Português (pt)**, **Inglês (en)**, **Espanhol (es)**.

---

## 8. Serviços Externos e Integrações

### Evolution API v2 — WhatsApp

| Parâmetro | Valor |
|-----------|-------|
| URL base | `http://localhost:8080` |
| Autenticação | Header `apikey: {EVOLUTION_API_KEY}` |
| Instância | `taxidabalada` |
| Gerenciador | PM2 (`evolution-api`) |
| Banco | PostgreSQL (`evolution`) |

**Endpoints utilizados pelo sistema:**

| Método | Endpoint | Uso |
|--------|----------|-----|
| POST | `/message/sendText/{instance}` | Enviar mensagem de texto |
| GET | `/instance/connectionState/{instance}` | Verificar status da conexão |
| GET | `/instance/connect/{instance}` | Obter QR Code |
| DELETE | `/instance/logout/{instance}` | Desconectar instância |
| DELETE | `/instance/delete/{instance}` | Deletar instância |
| POST | `/instance/create` | Criar nova instância |

---

### OSRM — Cálculo de Rota Real

**URL:** `https://router.project-osrm.org`

Calcula distância e tempo de viagem pelas ruas reais (OpenStreetMap).

**Requisição (frontend JavaScript):**
```
GET https://router.project-osrm.org/route/v1/driving/{lng_orig},{lat_orig};{lng_dest},{lat_dest}?overview=full&geometries=geojson
```

**Resposta utilizada:**
- `routes[0].distance` → distância em metros → divide por 1000 → km
- `routes[0].duration` → duração em segundos → divide por 60 → minutos
- `routes[0].geometry.coordinates` → array de `[lng, lat]` para desenhar no Leaflet

**Fallback (backend Python):**
Se OSRM falhar, usa `geopy.distance.geodesic` × 1.3 (fator de correção para vias).

---

### Mercado Pago — Pagamento (PIX e Cartão)

| Configuração | Variável de ambiente |
|-------------|---------------------|
| Access Token | `MERCADO_PAGO_ACCESS_TOKEN` |
| Public Key | `MERCADO_PAGO_PUBLIC_KEY` |
| Webhook Secret | `MERCADO_PAGO_WEBHOOK_SECRET` |

**Checkout Pro (Redirecionamento):**
1. Backend cria preferência de pagamento via Mercado Pago SDK
2. Redireciona usuário para checkout do Mercado Pago
3. Usuário paga com PIX ou cartão no ambiente Mercado Pago
4. Webhook `/pagamento/webhook/mercadopago` recebe confirmação
5. Callbacks redirecionam usuário de volta:
   - `/pagamento/mercadopago/success` - Pagamento aprovado
   - `/pagamento/mercadopago/failure` - Pagamento recusado
   - `/pagamento/mercadopago/pending` - Pagamento pendente

**Webhook Mercado Pago:**
- Aceita GET e POST
- Exento de proteção CSRF
- Processa notificações de pagamento
- Atualiza status do pagamento no banco

**Taxas Mercado Pago:**
- PIX: 0,99%
- Cartão de crédito: 2,99% + R$1,50
- Cartão de débito: 1,99% + R$1,50
4. Sistema aprova pagamento e envia comprovante

---

### PIX — Pagamento Instantâneo

PIX nativo sem gateway externo. Gera QR Code BR Code válido.

**Chaves de configuração (SystemConfig):**
- `pix_chave` — chave PIX (CPF, e-mail, telefone ou chave aleatória)
- `pix_beneficiario` — nome do recebedor
- `pix_cidade` — cidade do recebedor

**Formato do payload BR Code (EMV):**
```
00020126...   # Merchant Account Info
52040000      # Merchant Category Code
5303986       # Currency (BRL)
54{valor}     # Transaction Amount
5802BR        # Country Code
59{nome}      # Merchant Name
60{cidade}    # Merchant City
62{txid}      # Additional Data (TxID)
6304{crc16}   # CRC16 checksum
```

---

### Google Places API (New) — Autocomplete de Endereços

| Parâmetro | Valor |
|-----------|-------|
| SDK | Maps JavaScript API (`v=weekly`) |
| Biblioteca | `google.maps.importLibrary('places')` |
| Variável de ambiente | `GOOGLE_MAPS_API_KEY` |
| Restrição geográfica | `includedRegionCodes: ['br']` |
| Sessão de billing | `AutocompleteSessionToken` (renovado a cada seleção) |

**Classes utilizadas (Places API New):**

| Classe | Uso |
|--------|-----|
| `AutocompleteSessionToken` | Agrupa requisições de sugestão + fetch de detalhe para billing correto |
| `AutocompleteSuggestion.fetchAutocompleteSuggestions(request)` | Busca sugestões em tempo real |
| `placePrediction.toPlace()` | Converte sugestão em objeto `Place` |
| `place.fetchFields(['formattedAddress','location','displayName'])` | Busca lat/lng e endereço formatado |

**Fluxo do autocomplete:**
```
1. Usuário digita 3+ caracteres → debounce de 400ms
2. fetchAutocompleteSuggestions({ input, sessionToken, includedRegionCodes: ['br'] })
3. Renderiza dropdown com até 5 sugestões
4. Usuário seleciona → place.fetchFields() → salva lat/lng nos inputs hidden
5. sessionToken renovado → nova sessão de billing
6. Se GOOGLE_MAPS_API_KEY vazio → fallback automático para Nominatim
```

**Requisitos no Google Cloud Console:**
- APIs habilitadas: `Maps JavaScript API` + `Places API (New)`
- Restrição de referrer: domínio(s) do sistema na lista de HTTP referrers permitidos

---

### Leaflet.js — Mapas

Biblioteca JavaScript open-source para mapas interativos.

**CDN:** `https://unpkg.com/leaflet@1.9.4`
**Tiles:** OpenStreetMap (`https://{s}.tile.openstreetmap.org/`)

**Uso no sistema:**
- Seleção de origem/destino no formulário de agendamento
- Desenho do trajeto real (polyline do OSRM)
- Marcadores customizados: 🟢 origem, 🔴 destino
- Rastreamento ao vivo do motorista

---

### Flask-SocketIO — Rastreamento em Tempo Real

Protocolo WebSocket com fallback para polling.

| Configuração | Valor |
|-------------|-------|
| `async_mode` | `eventlet` |
| `cors_allowed_origins` | `*` |

**Salas (rooms):** cada corrida tem uma sala `ride_{codigo}`.
- Motorista emite `update_location` → servidor persiste no banco + retransmite
- Clientes na sala recebem `location_update` com lat/lng em tempo real

---

## 9. Scheduler — Tarefas Automáticas

**Arquivo:** `app/utils/scheduler_service.py`
**Biblioteca:** APScheduler 3.10.4 (`BackgroundScheduler`)
**Timezone:** `America/Sao_Paulo`

### Inicialização

```python
init_scheduler(app)  # chamado em create_app() apenas em produção
```

### Tarefas agendadas

| Job ID | Frequência | O que faz |
|--------|-----------|-----------|
| `lembretes_whatsapp` | A cada **30 minutos** | Verifica e envia lembretes |
| `avaliacoes_whatsapp` | A cada **1 hora** | Solicita avaliações |

### `_executar_lembretes(app)`

Executa dentro do contexto Flask:

1. **Lembrete 24h:** Busca corridas com `status` em `[agendado, confirmado]`, `agendada_para` entre agora+23h e agora+25h, `lembrete_24h_enviado == False` → chama `enviar_lembrete_agendamento()` → marca `lembrete_24h_enviado = True`

2. **Lembrete 2h:** Busca corridas com `agendada_para` entre agora+1h50min e agora+2h10min, `lembrete_2h_enviado == False` → chama `enviar_lembrete_2h()` → marca `lembrete_2h_enviado = True`

### `_solicitar_avaliacoes(app)`

Busca corridas com `status == 'concluido'`, `concluida_em` entre 1h e 2h atrás, `avaliacao_solicitada == False` → chama `solicitar_avaliacao()` → marca `avaliacao_solicitada = True`.

---

## 10. Comandos CLI

Disponíveis via `flask <comando>` ou `python run.py <comando>`:

| Comando | Descrição |
|---------|-----------|
| `flask init-db` | Cria todas as tabelas + popula dados iniciais (seed) |
| `flask create-admin` | Cria novo usuário admin interativamente |
| `flask update-company-name` | Atualiza nome da empresa no banco |
| `flask test-email` | Envia e-mail de teste para verificar configuração SMTP |
| `flask db migrate -m "msg"` | Gera nova migração (Flask-Migrate/Alembic) |
| `flask db upgrade` | Aplica migrações pendentes |
| `flask shell` | Shell interativo com modelos pré-importados |
| `flask reset-dados-teste --confirm` | Limpa todos os dados de teste (corridas, pagamentos, tickets, clientes) mantendo configs, serviços e admins |
| `flask reset-dados-teste --confirm --incluir-motoristas` | Idem + também apaga motoristas e seus perfis |
| `flask reset-total-corridas --confirm` | Recalcula `total_corridas` de todos os motoristas baseado nas corridas existentes |

---

## 11. Templates e Frontend

### `panel_base.html` — Layout do Painel

Template base de todas as páginas do painel (admin e cliente). Contém:
- **Sidebar** com navegação (admin e área do cliente)
- **Topbar** com breadcrumb, dropdown de perfil/logout, seletor de idioma
- **Flash messages** com auto-fechamento em 5 segundos
- **Overlay** para sidebar em mobile

### Sidebar — Links Admin

| Link | Ícone | Endpoint |
|------|-------|----------|
| Dashboard | speedometer2 | `admin.dashboard` |
| Corridas | car-front | `admin.corridas` |
| Novo Agendamento | calendar-plus | `admin.novo_agendamento` |
| Clientes | people | `admin.clientes` |
| Motoristas | car-front | `admin.motoristas` |
| Financeiro | cash-stack | `admin.financeiro` |
| Relatórios | bar-chart | `admin.relatorios` |
| Serviços | grid | `admin.servicos` |
| Mídia | images | `admin.midia` |
| WhatsApp | whatsapp | `admin.whatsapp_conexao` |
| Central de Mensagens | chat-dots | `admin.central_mensagens` |
| Usuários do Sistema | person-gear | `admin.usuarios` |
| Configurações | gear | `admin.configuracoes` |

### CSS — `app/static/css/sysagenda.css`

Classes customizadas principais:
- `.sidebar-sa` — Sidebar escura com gradiente
- `.topbar-sa` / `.main-content-sa` — Layout principal
- `.card-sa` — Cards com borda sutil
- `.btn-gold` — Botão dourado (cor da marca)
- `.text-gold` — Texto dourado
- `.bg-gold` — Fundo dourado
- `.nav-link.active` — Link ativo no sidebar

### Proteção CSRF no JavaScript

Todos os formulários HTML incluem `{{ csrf_token() }}` como campo oculto.
Requisições AJAX incluem header:
```javascript
'X-CSRFToken': document.querySelector('meta[name="csrf-token"]').content
```

---

## 12. Fluxos Principais do Sistema

### Fluxo completo de agendamento

```
Cliente acessa /cliente/agendar
    ↓
Preenche formulário (tipo, origem, destino, data)
    ↓
Clica "Calcular Rota e Valor"
    ↓ (JavaScript)
Chama OSRM API → obtém distância real + polyline
    ↓
Desenha rota nas ruas no mapa Leaflet
Exibe: distância, tempo estimado, valor
    ↓
Cliente clica "Confirmar Agendamento"
    ↓ (POST /cliente/agendar)
Backend cria Ride (status: aguardando_pagamento)
Notifica admin via WhatsApp
    ↓
Redireciona para /pagamento/checkout/<codigo>
    ↓
Cliente escolhe: PIX ou Cartão
    ↓ PIX                           ↓ Cartão
Gera QR Code BR Code              Stripe PaymentIntent
Envia PIX copia e cola WhatsApp   Stripe.js no frontend
Admin aprova manualmente          Webhook confirma
    ↓                                   ↓
Payment.status = 'aprovado'
Ride.status = 'confirmado'
Envia comprovante por e-mail e WhatsApp
```

### Fluxo de notificações WhatsApp

```
Evento ocorre
    ↓
Função em whatsapp_service.py é chamada
    ↓
_enviar_mensagem(numero, texto)
    ↓
POST https://localhost:8080/message/sendText/taxidabalada
Headers: { apikey: "..." }
Body: { number: "5573...", text: "..." }
    ↓
Evolution API → WhatsApp Business → Destinatário
```

---

## 13. Instalação e Deploy

### Desenvolvimento Local

```bash
# 1. Clonar/criar ambiente virtual
python -m venv venv
venv\Scripts\activate  # Windows
source venv/bin/activate  # Linux/Mac

# 2. Instalar dependências
pip install -r requirements.txt

# 3. Configurar variáveis de ambiente
cp .env.example .env
# Editar .env com suas configurações

# 4. Inicializar banco de dados
flask init-db

# 5. Executar
python run.py
# Acesse: http://localhost:7777
```

### Produção (VPS Ubuntu — Nginx + Gunicorn)

```bash
# No VPS
cd /var/www/sysagenda
source venv/bin/activate

# Atualizar código
git pull  # ou copiar arquivos

# Aplicar migrações (se houver novos modelos)
flask db upgrade
# OU para SQLite:
python3 -c "from app import create_app, db; app = create_app(); \
  app.app_context().__enter__(); db.create_all()"

# Reiniciar serviço
sudo systemctl restart taxidabalada
sudo systemctl status taxidabalada
```

### Serviço systemd (`sysagenda.service`)

```ini
[Unit]
Description=SysAgenda Flask App
After=network.target

[Service]
User=www-data
WorkingDirectory=/var/www/sysagenda
ExecStart=/var/www/sysagenda/venv/bin/gunicorn \
  --worker-class eventlet -w 1 \
  --bind 0.0.0.0:7777 \
  "run:app"
Restart=always

[Install]
WantedBy=multi-user.target
```

---

## 14. Variáveis de Ambiente

Arquivo `.env` na raiz do projeto:

```env
# ── Flask ──────────────────────────────────────────
FLASK_ENV=production          # development | production | testing
SECRET_KEY=chave-super-secreta-32-chars-minimo
PORT=7777

# ── Banco de Dados ──────────────────────────────────
DATABASE_URL=                 # Vazio = SQLite local
# Produção PostgreSQL:
# DATABASE_URL=postgresql://usuario:senha@localhost:5432/sysagenda

# ── E-mail SMTP ─────────────────────────────────────
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=true
MAIL_USERNAME=seu@gmail.com
MAIL_PASSWORD=senha-de-app-gmail
MAIL_DEFAULT_SENDER=seu@gmail.com
MAIL_REMETENTE_NOME=Taxi da Balada

# ── WhatsApp / Evolution API ────────────────────────
EVOLUTION_API_URL=http://localhost:8080
EVOLUTION_API_KEY=taxidabalada2024secretkey
EVOLUTION_INSTANCE=taxidabalada
WHATSAPP_DIRETO=5573988209509   # Número do admin para notificações

# ── Stripe ──────────────────────────────────────────
STRIPE_PUBLIC_KEY=pk_live_...
STRIPE_SECRET_KEY=sk_live_...
STRIPE_WEBHOOK_SECRET=whsec_...

# ── JWT (Tracking) ──────────────────────────────────
JWT_SECRET=jwt-chave-secreta

# ── Google Maps (Places Autocomplete) ──────────────
GOOGLE_MAPS_API_KEY=AIzaSy...    # Opcional — sem chave usa Nominatim como fallback

# ── Empresa ─────────────────────────────────────────
NOME_EMPRESA=Taxi da Balada
SLOGAN=Sua viagem, nosso compromisso
TELEFONE_CONTATO=+55 (73) 9 8820-9509
EMAIL_CONTATO=contato@taxidabalada.com.br
CIDADE_BASE=Vitória da Conquista, BA
VALOR_KM_URBANO=3.50
VALOR_KM_VIAGEM=2.80
VALOR_BANDEIRADA=5.50
VALOR_HORA_ESPERA=35.00
PERCENTUAL_ENTRADA=0.30
```

---

## 15. Erros e Depuração

### Logs do servidor

```bash
# Ver logs em tempo real
sudo journalctl -u taxidabalada -f

# Últimas 100 linhas
sudo journalctl -u taxidabalada -n 100
```

### Erros comuns e soluções

| Erro | Causa | Solução |
|------|-------|---------|
| `no such column: rides.avaliacao_solicitada` | Coluna nova não migrada | `flask db upgrade` ou `ALTER TABLE rides ADD COLUMN ...` |
| `BuildError: 'admin.usuarios'` | Rota referenciada não existe no VPS | Atualizar `admin.py` no VPS e reiniciar |
| `[WhatsApp] Evolution API não configurada` | `EVOLUTION_API_KEY` vazio | Verificar `.env` e reiniciar serviço |
| `OSRM error: Rota não encontrada` | Coordenadas inválidas ou sem rota | Verificar se origem e destino estão com coordenadas GPS |
| `Internal Server Error` no login | Rota no `panel_base.html` não existe | Atualizar arquivos no VPS |
| `No such command 'create-admin'` | `run.py` desatualizado no VPS | Atualizar `run.py` |

### Testar componentes individualmente

```bash
# Testar WhatsApp
python3 -c "
from app import create_app
from app.utils.whatsapp_service import _enviar_mensagem
app = create_app()
with app.app_context():
    ok = _enviar_mensagem('+5573988209509', 'Teste')
    print('OK' if ok else 'FALHOU')
"

# Testar e-mail
flask test-email

# Testar banco de dados
python3 -c "
from app import create_app, db
app = create_app()
with app.app_context():
    from app.models.user import User
    print(f'Usuários: {User.query.count()}')
"

# Verificar Evolution API diretamente
curl http://localhost:8080/instance/connectionState/taxidabalada \
  -H "apikey: taxidabalada2024secretkey"
```

---

*Documentação gerada automaticamente a partir do código-fonte do SysAgenda — Abril 2026*
