# Guia de Deploy no Ubuntu VPS

## 1. Acesso ao VPS

```bash
# Acesso via SSH
ssh root@seu-ip-vps
# Ou via SSH key
ssh -i /caminho/para/chave.pem root@seu-ip-vps
```

## 2. Configuração Inicial do Ubuntu

```bash
# Atualizar sistema
apt update && apt upgrade -y

# Criar usuário não-root (opcional mas recomendado)
adduser sysagenda
usermod -aG sudo sysagenda

# Configurar firewall (ufw)
ufw allow OpenSSH
ufw allow 80
ufw allow 443
ufw enable

# Instalar ferramentas essenciais
apt install -y git curl wget vim htop
```

## 3. Instalar Python e Dependências

```bash
# Instalar Python 3 e pip
apt install -y python3 python3-pip python3-venv

# Instalar dependências do sistema
apt install -y build-essential libpq-dev postgresql postgresql-contrib
```

## 4. Instalar PostgreSQL

```bash
# Instalar PostgreSQL
apt install -y postgresql postgresql-contrib

# Iniciar serviço
systemctl start postgresql
systemctl enable postgresql

# Criar banco de dados e usuário
sudo -u postgres psql
```

```sql
-- No psql
CREATE DATABASE sysagenda;
CREATE USER sysagenda WITH PASSWORD '159422';
GRANT ALL PRIVILEGES ON DATABASE sysagenda TO sysagenda;
\q
```

## 5. Clonar/Transferir o Código

```bash
# Criar diretório da aplicação
mkdir -p /var/www/sysagenda
cd /var/www/sysagenda

# Opção 1: Clonar do Git (se tiver repositório)
git clone https://github.com/seu-usuario/sysagenda.git .

# Opção 2: Transferir via SCP (do seu PC local)
# No seu PC local:
scp -r "C:\Users\j.freire\Documents\PC ANTIGO\meus docs\SysAgenda\*" root@seu-ip-vps:/var/www/sysagenda/

# Ajustar permissões
chown -R sysagenda:sysagenda /var/www/sysagenda
chmod -R 755 /var/www/sysagenda
```

## 6. Configurar Ambiente Virtual

```bash
cd /var/www/sysagenda
python3 -m venv venv
source venv/bin/activate

# Instalar dependências
pip install --upgrade pip
pip install -r requirements.txt
```

## 7. Configurar Variáveis de Ambiente

```bash
# Criar arquivo .env
vim .env
```

```bash
# Conteúdo do .env (adaptar valores)
FLASK_APP=run.py
FLASK_ENV=production
SECRET_KEY=chave-secreta-aleatoria-muito-longa
DATABASE_URL=postgresql://sysagenda:sua_senha_segura@localhost/sysagenda

# Configurações de Email
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USE_TLS=True
MAIL_USERNAME=seu-email@gmail.com
MAIL_PASSWORD=sua-app-password
MAIL_DEFAULT_SENDER=Taxi da Balada <seu-email@gmail.com>

# Configurações Stripe (usar chaves de produção)
STRIPE_PUBLIC_KEY=pk_live_...
STRIPE_SECRET_KEY=sk_live_...

# Configurações Twilio (opcional)
TWILIO_ACCOUNT_SID=...
TWILIO_AUTH_TOKEN=...
TWILIO_WHATSAPP_NUMBER=whatsapp:+...

# Configurações da Empresa
NOME_EMPRESA=Taxi da Balada
SLOGAN=Sua viagem, nosso compromisso
TELEFONE_CONTATO=(XX) XXXXX-XXXX
EMAIL_CONTATO=contato@taxidabalada.com
WHATSAPP_DIRETO=55XXXXXXXXXXX
```

## 8. Inicializar Banco de Dados

```bash
# Com ambiente virtual ativado
python run.py init-db
python run.py seed
```

## 9. Instalar e Configurar Gunicorn

```bash
# Instalar gunicorn
pip install gunicorn

# Testar gunicorn
gunicorn -w 4 -b 0.0.0.0:7777 run:app
# Ctrl+C para parar
```

## 10. Criar Serviço Systemd

```bash
vim /etc/systemd/system/sysagenda.service
```

```ini
[Unit]
Description=Gunicorn instance to serve SysAgenda
After=network.target

[Service]
User=sysagenda
Group=www-data
WorkingDirectory=/var/www/sysagenda
Environment="PATH=/var/www/sysagenda/venv/bin"
ExecStart=/var/www/sysagenda/venv/bin/gunicorn -w 4 -b 127.0.0.1:7777 run:app
Restart=always

[Install]
WantedBy=multi-user.target
```

```bash
# Iniciar e habilitar serviço
systemctl start sysagenda
systemctl enable sysagenda
systemctl status sysagenda
```

## 11. Instalar e Configurar Nginx

```bash
# Instalar Nginx
apt install -y nginx

# Criar configuração
vim /etc/nginx/sites-available/sysagenda
```

```nginx
server {
    listen 80;
    server_name taxidabalada.com.br www.taxidabalada.com.br;

    location / {
        proxy_pass http://127.0.0.1:7777;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # Arquivos estáticos (opcional)
    location /static {
        alias /var/www/sysagenda/app/static;
    }
}
```

```bash
# Habilitar configuração
ln -s /etc/nginx/sites-available/sysagenda /etc/nginx/sites-enabled/
rm /etc/nginx/sites-enabled/default

# Testar configuração
nginx -t

# Reiniciar Nginx
systemctl restart nginx
systemctl enable nginx
```

## 12. Configurar SSL com Let's Encrypt

```bash
# Instalar Certbot
apt install -y certbot python3-certbot-nginx

# Obter certificado SSL
certbot --nginx -d taxidabalada.com.br -d www.taxidabalada.com.br

# Renovação automática já está configurada
# Testar renovação
certbot renew --dry-run
```

## 13. Configurar Backup Automático

```bash
# Criar script de backup
vim /usr/local/bin/backup-sysagenda.sh
```

```bash
#!/bin/bash
BACKUP_DIR="/var/backups/sysagenda"
DATE=$(date +%Y%m%d_%H%M%S)
mkdir -p $BACKUP_DIR

# Backup do banco PostgreSQL
pg_dump -U sysagenda sysagenda > $BACKUP_DIR/sysagenda_db_$DATE.sql

# Backup dos arquivos
tar -czf $BACKUP_DIR/sysagenda_files_$DATE.tar.gz /var/www/sysagenda

# Remover backups antigos (manter últimos 7 dias)
find $BACKUP_DIR -type f -mtime +7 -delete
```

```bash
# Tornar executável
chmod +x /usr/local/bin/backup-sysagenda.sh

# Adicionar ao crontab (backup diário às 2h)
crontab -e
# Adicionar linha:
0 2 * * * /usr/local/bin/backup-sysagenda.sh
```

## 14. Monitoramento e Logs

```bash
# Logs do aplicação
journalctl -u sysagenda -f

# Logs do Nginx
tail -f /var/log/nginx/error.log
tail -f /var/log/nginx/access.log

# Logs do PostgreSQL
tail -f /var/log/postgresql/postgresql-*.log
```

## 15. Comandos Úteis

```bash
# Reiniciar aplicação
systemctl restart sysagenda

# Reiniciar Nginx
systemctl restart nginx

# Ver status
systemctl status sysagenda
systemctl status nginx

# Atualizar código
cd /var/www/sysagenda
git pull  # ou transferir novos arquivos
source venv/bin/activate
pip install -r requirements.txt
systemctl restart sysagenda
```

## 16. Segurança Adicional

```bash
# Desabilitar login root via SSH
vim /etc/ssh/sshd_config
# Alterar: PermitRootLogin no

# Reiniciar SSH
systemctl restart sshd

# Instalar fail2ban (proteção contra ataques de força bruta)
apt install -y fail2ban
systemctl enable fail2ban
systemctl start fail2ban
```

## Verificação Final

```bash
# Testar se aplicação está respondendo
curl http://localhost:5000

# Testar via domínio
curl https://seu-dominio.com
```

## Troubleshooting

```bash
# Se Nginx retornar 502 Bad Gateway
# Verificar se gunicorn está rodando
systemctl status sysagenda

# Se erro de banco de dados
# Verificar PostgreSQL
systemctl status postgresql

# Verificar conexão
sudo -u postgres psql -c "SELECT version();"

# Se erro de permissão
chown -R sysagenda:sysagenda /var/www/sysagenda
chmod -R 755 /var/www/sysagenda
```
