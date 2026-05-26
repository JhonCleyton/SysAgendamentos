<div align="center">

# 🚗 SysAgenda

**Plataforma completa de agendamento e gerenciamento de transporte privado**

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Flask](https://img.shields.io/badge/Flask-3.0-000000?style=for-the-badge&logo=flask&logoColor=white)](https://flask.palletsprojects.com)
[![Bootstrap](https://img.shields.io/badge/Bootstrap-5.3-7952B3?style=for-the-badge&logo=bootstrap&logoColor=white)](https://getbootstrap.com)
[![SQLite](https://img.shields.io/badge/SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white)](https://sqlite.org)
[![License](https://img.shields.io/badge/Licença-Proprietária-red?style=for-the-badge)](LICENSE)

> Desenvolvido por **[Jhon Cleyton](https://www.linkedin.com/in/jhon-freire)** — [JC Byte • Solução em Tecnologia](https://jhoncleyton.dev)

</div>

---

## 📋 Sobre o Projeto

O **SysAgenda** é uma plataforma web profissional desenvolvida sob medida para gestão completa de serviços de transporte privado — incluindo corridas urbanas, viagens intermunicipais e passeios turísticos.

O sistema oferece um ecossistema integrado com:
- Agendamento online com cálculo de rota real (OpenStreetMap)
- Pagamentos via **Mercado Pago** (PIX e cartão de crédito)
- Rastreamento ao vivo do motorista via WebSocket
- Notificações automáticas por **WhatsApp** e **e-mail**
- Painel administrativo completo com relatórios financeiros
- Central de mensagens para comunicação com clientes
- Sistema de helpdesk/tickets para suporte
- Gestão de tipos de veículos (1 a 50 passageiros)
- Política de cancelamento com cálculo automático de multas

---

## ✨ Funcionalidades

### Para o Cliente
- 🗓️ **Agendamento online** com mapa interativo e cálculo de rota real nas vias
- � **Seleção de veículo** — Carro, SUV, Van 7/12, Micro-ônibus 22, Ônibus 46 (1-50 pax)
- � **Pagamento integrado** — Mercado Pago (PIX e cartão de crédito)
- 📍 **Rastreamento ao vivo** — acompanhe o motorista em tempo real no mapa
- � **Botão "Usar localização atual"** — preenche o endereço de origem automaticamente via GPS do dispositivo
- �📱 **Notificações WhatsApp** — confirmação, lembretes 24h e 2h, comprovante de pagamento
- � **E-mails automáticos** — confirmação de agendamento, status da corrida, recibo
- 🏠 **Endereços favoritos** — salve Casa, Trabalho e outros locais frequentes
- 🌐 **Multilíngue** — Português, Inglês e Espanhol
- 🎫 **Sistema de tickets** — suporte via helpdesk
- ❌ **Cancelamento online** — com cálculo automático de multas conforme política

### Para o Administrador
- 📊 **Dashboard** com KPIs em tempo real — corridas, receita, clientes
- 🚗 **Gestão de corridas** — confirmar, iniciar, concluir, cancelar com notificação automática
- 💳 **Painel financeiro** — receita por período, por método de pagamento
- 📈 **Relatórios** com filtros por data e exportação
- 💬 **Central de mensagens** — envio em massa ou individual via WhatsApp e e-mail
- 🎫 **Helpdesk/Tickets** — gerenciamento de solicitações de suporte
- � **Gestão de veículos** — tipos de veículos com capacidades e multiplicadores
- � **Gestão do WhatsApp** — conexão via QR Code, status, reconexão, mensagem de teste
- 🖼️ **Gestão de mídia** — carousel, galeria e banners da landing page
- ⚙️ **Configurações dinâmicas** — nome da empresa, preços, redes sociais, tudo editável pelo admin
- 📚 **Documentação integrada** — acessível em Menu Admin → Documentação, com busca e sumário interativos
- 📍 **Autocomplete de endereços** — Google Places API com cobertura total no Brasil + fallback Nominatim gratuito
- 🚗 **Gestão de motoristas** — listagem, edição completa de perfil (CNH, veículo, avaliação)
- 👤 **Gestão de usuários do sistema** — criar, editar e excluir admins/motoristas com proteções (auto-exclusão, FK)
- 🧹 **Limpeza de dados de teste** — CLI `reset-dados-teste` para apagar corridas, clientes e motoristas antes da entrega

---

## 🛠️ Stack Tecnológica

| Camada | Tecnologia |
|--------|-----------|
| **Backend** | Python 3.12 + Flask 3.0 |
| **ORM / Banco** | SQLAlchemy 2.0 + SQLite (dev) / PostgreSQL (prod) |
| **Autenticação** | Flask-Login + bcrypt |
| **Formulários** | Flask-WTF + CSRF Protection |
| **E-mail** | Flask-Mail + SMTP |
| **WebSocket** | Flask-SocketIO + Eventlet |
| **Scheduler** | APScheduler 3.10 |
| **Pagamentos** | Mercado Pago API (PIX e cartão) |
| **WhatsApp** | Evolution API v2 |
| **Mapas** | Leaflet.js + OpenStreetMap |
| **Roteamento** | OSRM (OpenStreetMap Routing Machine) |
| **Autocomplete de endereço** | Google Places API (New) |
| **Frontend** | Bootstrap 5.3 + Bootstrap Icons |
| **i18n** | Flask-Babel + dicionários customizados |
| **Migrações** | Flask-Migrate (Alembic) |
| **Servidor** | Gunicorn + Nginx (produção) |

---

## 🏗️ Estrutura do Projeto

```
SysAgenda/
├── run.py                    # Ponto de entrada + CLI commands
├── config.py                 # Configurações dev/prod/test
├── requirements.txt          # Dependências Python
├── .env                      # Variáveis de ambiente
├── DOCUMENTACAO.md           # Documentação técnica completa
├── app/commands.py           # Comandos CLI (limpeza de dados, recalcular estatísticas)
│
└── app/
    ├── __init__.py           # Application Factory (create_app)
    ├── models/               # SQLAlchemy models
    │   ├── user.py           # User (autenticação, roles)
    │   ├── ride.py           # Ride (corridas, rastreamento, cancelamento)
    │   ├── payment.py        # Payment (Mercado Pago PIX/cartão)
    │   ├── service.py        # Service (tipos de serviço)
    │   ├── address.py        # Address (endereços favoritos)
    │   ├── media.py          # MediaItem (carousel, galeria)
    │   ├── config.py         # SystemConfig (configs editáveis)
    │   ├── message.py        # MessageLog (histórico de envios)
    │   ├── vehicle_type.py   # VehicleType (tipos de veículo)
    │   ├── ticket.py         # Ticket + TicketMessage (helpdesk)
    │   └── user.py           # User (autenticação, roles)
    ├── routes/               # Blueprints
    │   ├── main.py           # Landing page pública
    │   ├── auth.py           # Login, cadastro, recuperação
    │   ├── client.py         # Painel do cliente (dashboard, agendar, histórico, tickets)
    │   ├── admin.py          # Painel administrativo (corridas, financeiro, tickets, veículos)
    │   ├── payment.py        # Checkout, Mercado Pago PIX/cartão, webhooks
    │   ├── tracking.py       # Rastreamento + Socket.IO
    │   ├── api.py            # API REST interna
    │   └── services.py       # Catálogo de serviços
    ├── utils/
    │   ├── whatsapp_service.py   # Integração Evolution API
    │   ├── email_service.py      # Envio de e-mails
    │   ├── scheduler_service.py  # Lembretes automáticos
    │   ├── context_processors.py # Variáveis globais de template
    │   ├── helpers.py            # Funções auxiliares
    │   ├── validators.py         # CPF, telefone, CEP
    │   └── i18n.py               # Traduções PT/EN/ES
    ├── templates/            # Jinja2 HTML templates
    └── static/               # CSS, JS, uploads
```

---

## 🚀 Instalação

### Pré-requisitos

- Python 3.12+
- pip
- Git
- (Produção) Evolution API v2 rodando, PostgreSQL, Nginx

### Desenvolvimento local

```bash
# 1. Clone o repositório
git clone https://github.com/JhonCleyton/SysAgenda.git
cd SysAgenda

# 2. Crie e ative o ambiente virtual
python -m venv venv

# Windows
venv\Scripts\activate
# Linux / macOS
source venv/bin/activate

# 3. Instale as dependências
pip install -r requirements.txt

# 4. Configure as variáveis de ambiente
cp .env.example .env
# Edite o arquivo .env com suas configurações

# 5. Inicialize o banco de dados
flask init-db

# 6. Execute o servidor
python run.py
```

Acesse: **http://localhost:7777**

**Credenciais padrão do admin:**
- E-mail: `admin@taxidabalada.com.br`
- Senha: `Admin@123`

> ⚠️ Altere a senha imediatamente após o primeiro acesso!

---

## ⚙️ Configuração

Copie `.env.example` para `.env` e preencha:

```env
# Flask
FLASK_ENV=development
SECRET_KEY=sua-chave-super-secreta-aqui
PORT=7777

# Banco de dados (vazio = SQLite local)
DATABASE_URL=

# E-mail
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USERNAME=seu@gmail.com
MAIL_PASSWORD=senha-de-app

# WhatsApp (Evolution API)
EVOLUTION_API_URL=http://localhost:8080
EVOLUTION_API_KEY=sua-api-key
EVOLUTION_INSTANCE=nome-da-instancia

# Mercado Pago
MERCADO_PAGO_ACCESS_TOKEN=APP_USR-...
MERCADO_PAGO_PUBLIC_KEY=APP_USR-...
MERCADO_PAGO_WEBHOOK_SECRET=...

# Google Maps (autocomplete de endereços) — opcional
GOOGLE_MAPS_API_KEY=AIzaSy...sua_chave    # Sem chave usa Nominatim como fallback

# Empresa
NOME_EMPRESA=Taxi da Balada
TELEFONE_CONTATO=(73) 9 8820-9509
```

Consulte o `.env.example` para a lista completa de variáveis.

---

## 🗄️ Banco de Dados

### Inicializar (primeira vez)

```bash
flask init-db
```

### Criar novo admin

```bash
flask create-admin
```

### Migrações (ao modificar models)

```bash
flask db migrate -m "descrição da mudança"
flask db upgrade
```

---

## 📡 Principais Endpoints da API

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| `POST` | `/api/v1/calcular-rota` | Calcula distância e valor via OSRM |
| `GET` | `/api/v1/servicos` | Lista serviços disponíveis |
| `GET` | `/api/v1/enderecos` | Endereços favoritos do usuário |
| `POST` | `/tracking/api/location/<codigo>` | Atualiza posição GPS do motorista |
| `GET` | `/tracking/api/location/<codigo>` | Consulta posição atual |
| `GET` | `/api/v1/health` | Health check |

---

## 🔌 Integrações Externas

### WhatsApp — Evolution API v2
Notificações automáticas em todos os eventos do ciclo da corrida.
```
POST /message/sendText/{instance}
Headers: { apikey: "..." }
```

### OSRM — Roteamento Real
Cálculo de distância e tempo pelas vias reais (OpenStreetMap).
```
GET https://router.project-osrm.org/route/v1/driving/{lng},{lat};{lng},{lat}
```

### Mercado Pago — Pagamento (PIX e Cartão)
Integração completa com Checkout Pro para PIX e cartão de crédito/débito.
Webhooks para confirmação automática de pagamentos.

**Taxas:**
- PIX: 0,99%
- Cartão de crédito: 2,99% + R$1,50
- Cartão de débito: 1,99% + R$1,50

### Google Places API (New) — Autocomplete de Endereços
Busca em tempo real enquanto o usuário digita. Cobertura completa no Brasil.
```
APIs habilitadas no Google Cloud: Maps JavaScript API + Places API (New)
Restrição de referrer: domínio(s) do sistema
Fallback automático: Nominatim (sem custo) quando a chave não está configurada
```

---

## 🤖 Comandos CLI

```bash
flask init-db                          # Inicializa banco e dados padrão
flask create-admin                     # Cria usuário administrador
flask update-company-name            # Atualiza nome da empresa
flask test-email                     # Testa configuração de e-mail
flask db migrate -m "msg"            # Gera migração
flask db upgrade                     # Aplica migrações
flask reset-dados-teste --confirm    # Limpa dados de teste (corridas, pagamentos, clientes)
flask reset-dados-teste --confirm --incluir-motoristas  # Idem + apaga motoristas
flask reset-total-corridas --confirm # Recalcula total de corridas dos motoristas
```

---

## 🚢 Deploy em Produção (VPS Ubuntu)

```bash
# Instalar dependências do sistema
sudo apt update && sudo apt install python3-pip python3-venv nginx -y

# Clonar e configurar
cd /var/www
git clone https://github.com/JhonCleyton/SysAgenda.git sysagenda
cd sysagenda
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Configurar .env para produção
cp .env.example .env
nano .env  # FLASK_ENV=production, DATABASE_URL=postgresql://...

# Inicializar banco
flask init-db

# Configurar systemd
sudo cp sysagenda.service /etc/systemd/system/
sudo systemctl enable sysagenda
sudo systemctl start sysagenda
```

Consulte o arquivo `DEPLOYMENT_GUIDE.md` para instruções detalhadas de Nginx, SSL e Evolution API.

### Rodar Gunicorn em Background (Produção)

Para rodar o servidor em background e liberar o terminal:

**Opção 1 - Com nohup (recomendado):**
```bash
nohup gunicorn -w 4 -b 127.0.0.1:7777 run:app > gunicorn.log 2>&1 &
```
- O servidor roda em background
- Logs são salvos em `gunicorn.log`
- Continua rodando mesmo se desconectar do SSH

**Opção 2 - Com & (simples):**
```bash
gunicorn -w 4 -b 127.0.0.1:7777 run:app &
```

**Opção 3 - Com screen (permite reconectar):**
```bash
screen -S sysagenda
gunicorn -w 4 -b 127.0.0.1:7777 run:app
# Pressione Ctrl+A, depois D para desconectar
# Para reconectar: screen -r sysagenda
```

**Para parar o servidor:**
```bash
pkill -f gunicorn
```

**Para verificar logs em tempo real:**
```bash
tail -f gunicorn.log
```

---

## 📚 Documentação

A documentação técnica completa está disponível em:
- **Arquivo:** [`DOCUMENTACAO.md`](DOCUMENTACAO.md) — cobrindo todos os modelos, rotas, funções, integrações e fluxos
- **No sistema:** Menu Admin → **Documentação** (com busca e sumário interativos)

---

## 👨‍💻 Desenvolvedor

<div align="center">

**Jhon Cleyton Freire**
*Desenvolvedor Full Stack*

*JC Byte — Solução em Tecnologia*

[![LinkedIn](https://img.shields.io/badge/LinkedIn-jhon--freire-0077B5?style=for-the-badge&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/jhon-freire)
[![GitHub](https://img.shields.io/badge/GitHub-JhonCleyton-181717?style=for-the-badge&logo=github&logoColor=white)](https://github.com/JhonCleyton)
[![Instagram](https://img.shields.io/badge/Instagram-jhoncleyton.dev-E4405F?style=for-the-badge&logo=instagram&logoColor=white)](https://www.instagram.com/jhoncleyton.dev)
[![WhatsApp](https://img.shields.io/badge/WhatsApp-%2B55%2073%209%209854--7855-25D366?style=for-the-badge&logo=whatsapp&logoColor=white)](https://wa.me/557399854785)
[![Portfólio](https://img.shields.io/badge/Portfólio-jhoncleyton.dev-FFB400?style=for-the-badge&logo=globe&logoColor=white)](https://jhoncleyton.dev)
[![E-mail](https://img.shields.io/badge/E--mail-jhoncleyton%40jhoncleyton.dev-EA4335?style=for-the-badge&logo=gmail&logoColor=white)](mailto:jhoncleyton@jhoncleyton.dev)

</div>

---

## 📄 Licença

Este software é proprietário. Todos os direitos reservados.

O código-fonte foi desenvolvido exclusivamente por **Jhon Cleyton / JC Byte** para uso do cliente contratante. É proibida a reprodução, distribuição ou venda sem autorização expressa do desenvolvedor.

Para licenciamento ou desenvolvimento de sistemas personalizados, entre em contato:
- ✉️ jhoncleyton@jhoncleyton.dev
- 🌐 [jhoncleyton.dev](https://jhoncleyton.dev)
- 📱 [+55 73 9 9854-7855](https://wa.me/557399854785)

---

<div align="center">

**© 2025 JC Byte — Solução em Tecnologia. Desenvolvido por Jhon Cleyton.**

</div>
