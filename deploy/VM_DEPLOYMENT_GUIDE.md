# RecruitIQ — Virtual Machine (VM) Production Deployment Guide

This guide covers deploying **RecruitIQ** onto any Linux Virtual Machine (Ubuntu 22.04 / 24.04 LTS recommended) on AWS EC2, DigitalOcean Droplets, Hetzner, Google Cloud Compute Engine, Azure Virtual Machines, or Linode.

---

## 1. Hardware & System Prerequisites

- **OS**: Ubuntu 22.04 LTS or 24.04 LTS (x86_64 or ARM64)
- **Minimum Specs**: 1 vCPU, 2 GB RAM, 20 GB SSD
- **Recommended Specs**: 2 vCPUs, 4 GB RAM, 40+ GB SSD (especially when processing large PDF/DOCX resumes and OCR)
- **Open Inbound Ports** in your cloud firewall/security group:
  - Port `22` (SSH)
  - Port `80` (HTTP)
  - Port `443` (HTTPS)

---

## Method 1: Native Systemd + Nginx + SSL (Recommended)

This method provides native Linux performance, automatic systemd service supervision, multi-worker concurrency, and SSL via Let's Encrypt.

### Step 1: Update OS & Install System Dependencies

Connect to your VM via SSH:

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y python3 python3-pip python3-venv git nginx certbot python3-certbot-nginx tesseract-ocr curl ufw
```

*Note: `tesseract-ocr` enables high-accuracy text extraction from scanned PDF and image resumes.*

---

### Step 2: Create a Dedicated Service User & App Directory

```bash
# Create dedicated system user
sudo useradd -r -s /bin/bash -m recruitiq

# Create target directory
sudo mkdir -p /var/www/recruitiq
sudo chown -R recruitiq:recruitiq /var/www/recruitiq
```

---

### Step 3: Clone / Copy Code to the VM

Switch to the `recruitiq` user or copy your files into `/var/www/recruitiq`:

```bash
sudo -u recruitiq git clone https://github.com/your-username/RecruitIQ.git /var/www/recruitiq
cd /var/www/recruitiq
```

Ensure the data storage folders exist with appropriate permissions:
```bash
sudo -u recruitiq mkdir -p /var/www/recruitiq/data/documents /var/www/recruitiq/data/backups
```

---

### Step 4: Create Python Virtual Environment & Install Dependencies

```bash
cd /var/www/recruitiq
sudo -u recruitiq python3 -m venv .venv
sudo -u recruitiq /var/www/recruitiq/.venv/bin/pip install --upgrade pip
sudo -u recruitiq /var/www/recruitiq/.venv/bin/pip install -r requirements.txt
```

---

### Step 5: Configure Environment Variables

Copy the production environment template:

```bash
sudo -u recruitiq cp deploy/.env.production.example .env
sudo -u recruitiq nano .env
```

Generate a secure secret key:
```bash
python3 -c "import secrets; print(secrets.token_hex(32))"
```
Paste that value into `SECRET_KEY=...` in your `.env`.

Set permissions so only the `recruitiq` user can read secrets:
```bash
sudo chmod 600 /var/www/recruitiq/.env
```

---

### Step 6: Initialize / Seed Admin Account

Run the admin bootstrap script to verify the database and set the admin account:

```bash
sudo -u recruitiq /var/www/recruitiq/.venv/bin/python reset_admin.py
```
*(Optionally run `sudo -u recruitiq /var/www/recruitiq/.venv/bin/python seed_demo_operations.py` if setting up a demo/staging environment).*

---

### Step 7: Configure Systemd Service

Copy the prepared systemd service unit:

```bash
sudo cp deploy/recruitiq.service /etc/systemd/system/recruitiq.service
sudo systemctl daemon-reload
sudo systemctl enable recruitiq
sudo systemctl start recruitiq
```

Verify service status:
```bash
sudo systemctl status recruitiq
```

View live logs at any time:
```bash
sudo journalctl -u recruitiq -f
```

---

### Step 8: Configure Nginx as Reverse Proxy

Copy the pre-configured Nginx config:

```bash
sudo cp deploy/nginx.conf /etc/nginx/sites-available/recruitiq
```

Edit the domain or VM IP in `/etc/nginx/sites-available/recruitiq`:
```bash
sudo nano /etc/nginx/sites-available/recruitiq
# Change: server_name yourdomain.com;
```

Enable the site and verify syntax:
```bash
sudo ln -sf /etc/nginx/sites-available/recruitiq /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t
sudo systemctl restart nginx
```

---

### Step 9: Install Free SSL Certificate (HTTPS)

If you have a domain pointed to your VM IP:

```bash
sudo certbot --nginx -d yourdomain.com -d www.yourdomain.com
```
*Certbot will automatically configure HTTPS, HTTP->HTTPS redirection, and automated certificate renewals.*

---

### Step 10: Enable Linux Firewall (UFW)

```bash
sudo ufw allow OpenSSH
sudo ufw allow 'Nginx Full'
sudo ufw enable
```

Test the health endpoint:
```bash
curl -I http://localhost:8000/health
```

---

## Method 2: Containerized Deployment (Docker & Docker Compose)

If you prefer containerization:

### 1. Install Docker & Docker Compose on the VM

```bash
sudo apt update
sudo apt install -y docker.io docker-compose-v2
sudo systemctl enable docker
sudo systemctl start docker
sudo usermod -aG docker $USER
```

### 2. Copy Code & Build Container

```bash
git clone https://github.com/your-username/RecruitIQ.git /opt/recruitiq
cd /opt/recruitiq
cp deploy/.env.production.example .env
nano .env # Configure SECRET_KEY and settings
```

### 3. Launch with Docker Compose

```bash
docker compose up -d --build
```

Check running container status:
```bash
docker compose ps
docker compose logs -f
```

The database (`recruitiq.db`), resumes (`data/documents`), and backups (`data/backups`) are safely mounted into `./data` on the host VM disk, surviving container restarts and upgrades.

---

## Maintenance & Backups

### Automated Daily Database Backup
Add a daily cron job to backup the database:

```bash
sudo crontab -e
```
Add:
```cron
0 2 * * * cp /var/www/recruitiq/data/recruitiq.db /var/www/recruitiq/data/backups/recruitiq_$(date +\%F).db
```

### Application Updates
When pulling updates from Git:
```bash
cd /var/www/recruitiq
sudo -u recruitiq git pull
sudo -u recruitiq /var/www/recruitiq/.venv/bin/pip install -r requirements.txt
sudo systemctl restart recruitiq
```
