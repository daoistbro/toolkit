#!/usr/bin/env python3
"""
Email Skill Core Module
提供SMTP邮件发送和IMAP邮件接收功能
"""

import os
import json
import smtplib
import imaplib
import ssl
import email
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from pathlib import Path
import base64
from datetime import datetime

# 配置文件路径
CONFIG_DIR = Path.home() / ".openclaw"
CONFIG_FILE = CONFIG_DIR / "email_config.json"

# 确保配置目录存在
CONFIG_DIR.mkdir(parents=True, exist_ok=True)

class EmailSkill:
    def __init__(self):
        self.config = self._load_config()

    def _load_config(self):
        """加载SMTP配置"""
        if CONFIG_FILE.exists():
            with open(CONFIG_FILE, 'r') as f:
                return json.load(f)
        return None

    def _save_config(self, config):
        """保存配置（密码base64编码）"""
        if 'password' in config:
            # 简单base64编码（非加密，仅避免明文）
            encoded = base64.b64encode(config['password'].encode()).decode('utf-8')
            config['password'] = encoded

        with open(CONFIG_FILE, 'w') as f:
            json.dump(config, f, indent=2)
        CONFIG_FILE.chmod(0o600)

    def configure_smtp(self, host, port, username, password, use_tls=True):
        """配置SMTP服务器"""
        config = {
            'host': host,
            'port': port,
            'username': username,
            'password': password,
            'use_tls': use_tls
        }
        self._save_config(config)
        self.config = self._load_config()
        return {"status": "success", "message": "SMTP configuration saved"}

    def get_smtp_config(self):
        """获取当前配置（不包含密码）"""
        if not self.config:
            return None
        return {
            'host': self.config.get('host'),
            'port': self.config.get('port'),
            'username': self.config.get('username'),
            'use_tls': self.config.get('use_tls')
        }

    def clear_smtp_config(self):
        """清除配置"""
        if CONFIG_FILE.exists():
            CONFIG_FILE.unlink()
        self.config = None
        return {"status": "success", "message": "Configuration cleared"}

    def clear_imap_config(self):
        """清除IMAP配置"""
        if not self.config:
            return {"status": "error", "message": "No configuration to clear"}

        # 只清除IMAP相关字段
        for key in list(self.config.keys()):
            if key.startswith('imap_'):
                del self.config[key]

        self._save_config(self.config)
        return {"status": "success", "message": "IMAP configuration cleared"}

    # IMAP 相关方法
    def _get_imap_password(self):
        """获取IMAP密码（如果配置了imap）"""
        if not self.config or 'imap_password' not in self.config:
            return None
        encoded = base64.b64decode(self.config['imap_password'])
        return encoded.decode('utf-8')

    def configure_imap(self, host, port=993, username=None, password=None, use_ssl=True):
        """配置IMAP服务器"""
        if not self.config:
            raise ValueError("SMTP must be configured first")

        if username is None:
            username = self.config['username']
        if password is None:
            # 从SMTP配置获取原始密码（解码）
            pwd = base64.b64decode(self.config['password']).decode('utf-8')
            password = pwd

        self.config['imap_host'] = host
        self.config['imap_port'] = port
        self.config['imap_use_ssl'] = use_ssl
        self.config['imap_password'] = base64.b64encode(password.encode()).decode('utf-8')

        self._save_config(self.config)
        return {"status": "success", "message": "IMAP configuration saved"}

    def get_imap_config(self):
        """获取IMAP配置"""
        if not self.config:
            return None
        return {
            'host': self.config.get('imap_host'),
            'port': self.config.get('imap_port'),
            'username': self.config.get('username'),
            'use_ssl': self.config.get('imap_use_ssl')
        }

    def _connect_imap(self):
        """连接到IMAP服务器"""
        if not self.config or 'imap_host' not in self.config:
            raise ValueError("IMAP not configured")

        host = self.config['imap_host']
        port = self.config['imap_port']
        username = self.config['username']
        password = self._get_imap_password()

        if self.config.get('imap_use_ssl'):
            context = ssl.create_default_context()
            imap = imaplib.IMAP4_SSL(host, port, ssl_context=context)
        else:
            imap = imaplib.IMAP4(host, port)

        imap.login(username, password)
        return imap

    def list_folders(self):
        """列出所有文件夹"""
        imap = self._connect_imap()
        try:
            result, folders = imap.list()
            if result != 'OK':
                raise Exception(f"Failed to list folders: {result}")
            folder_list = []
            for folder in folders:
                # folder格式: (b'/', b'INBOX', b'Sent', ...)
                parts = folder.decode().split(' "/" ')
                if len(parts) >= 2:
                    folder_list.append(parts[-1].strip('"'))
            return {"status": "success", "folders": folder_list}
        finally:
            imap.logout()

    def select_folder(self, folder='INBOX', readonly=True):
        """选择文件夹并返回邮件数量"""
        imap = self._connect_imap()
        try:
            result, data = imap.select(folder, readonly=readonly)
            if result != 'OK':
                raise Exception(f"Failed to select folder: {result}")
            message_count = int(data[0])
            return {"status": "success", "folder": folder, "message_count": message_count}
        finally:
            imap.logout()

    def search_emails(self, criteria='ALL', folder='INBOX'):
        """搜索邮件，返回UID列表"""
        imap = self._connect_imap()
        try:
            imap.select(folder)
            result, data = imap.uid('SEARCH', None, criteria)
            if result != 'OK':
                raise Exception(f"Search failed: {result}")
            uids = data[0].split()
            return {"status": "success", "uids": [uid.decode() for uid in uids]}
        finally:
            imap.logout()

    def fetch_message(self, uid, folder='INBOX', include_body=True, include_headers=True):
        """获取特定邮件内容"""
        imap = self._connect_imap()
        try:
            imap.select(folder)
            # 构建FETCH命令
            fetch_parts = []
            if include_headers:
                fetch_parts.append('(RFC822.HEADER)')
            if include_body:
                fetch_parts.append('(RFC822.TEXT)')
            if not fetch_parts:
                fetch_parts.append('(RFC822)')

            result, data = imap.uid('FETCH', uid, ' '.join(fetch_parts))
            if result != 'OK':
                raise Exception(f"Fetch failed: {result}")

            if not data or data[0] is None:
                return {"status": "error", "message": "Message not found"}

            raw_email = data[0][1]
            msg = email.message_from_bytes(raw_email)

            # 解析邮件
            parsed = {
                'uid': uid,
                'subject': msg.get('Subject', ''),
                'from': msg.get('From', ''),
                'to': msg.get('To', ''),
                'date': msg.get('Date', ''),
                'cc': msg.get('Cc', ''),
                'body': '',
                'attachments': []
            }

            # 提取正文和附件
            if msg.is_multipart():
                for part in msg.walk():
                    content_type = part.get_content_type()
                    content_disposition = str(part.get('Content-Disposition'))

                    if content_type == 'text/plain' and 'attachment' not in content_disposition:
                        parsed['body'] = part.get_payload(decode=True).decode('utf-8', errors='ignore')
                    elif content_type == 'text/html' and include_body and not parsed['body']:
                        parsed['body'] = part.get_payload(decode=True).decode('utf-8', errors='ignore')
                    elif 'attachment' in content_disposition:
                        filename = part.get_filename()
                        if filename:
                            parsed['attachments'].append({
                                'filename': filename,
                                'content_type': content_type,
                                'size': len(part.get_payload(decode=True))
                            })
            else:
                body = msg.get_payload(decode=True)
                if body:
                    parsed['body'] = body.decode('utf-8', errors='ignore')

            return {"status": "success", "message": parsed}

        finally:
            imap.logout()

    def delete_message(self, uid, folder='INBOX'):
        """删除邮件（标记为删除）"""
        imap = self._connect_imap()
        try:
            imap.select(folder)
            result, _ = imap.uid('STORE', uid, '+FLAGS', '\\Deleted')
            if result != 'OK':
                raise Exception(f"Delete flag failed: {result}")
            imap.expunge()
            return {"status": "success", "message": f"Message {uid} deleted"}
        finally:
            imap.logout()

    def mark_as_read(self, uid, folder='INBOX'):
        """标记邮件为已读"""
        imap = self._connect_imap()
        try:
            imap.select(folder)
            result, _ = imap.uid('STORE', uid, '+FLAGS', '\\Seen')
            if result != 'OK':
                raise Exception(f"Flag update failed: {result}")
            return {"status": "success", "message": f"Message {uid} marked as read"}
        finally:
            imap.logout()

    def get_unread_count(self, folder='INBOX'):
        """获取未读邮件数量"""
        imap = self._connect_imap()
        try:
            imap.select(folder)
            result, data = imap.search(None, 'UNSEEN')
            if result != 'OK':
                raise Exception(f"Search failed: {result}")
            uids = data[0].split()
            return {"status": "success", "unread_count": len(uids)}
        finally:
            imap.logout()

    def send_email(self, to, subject, body, html_body=None, attachments=None, cc=None, bcc=None):
        """发送邮件"""
        if not self.config:
            raise ValueError("SMTP not configured. Call configure_smtp() first.")

        # 解码密码
        password = base64.b64decode(self.config['password']).decode('utf-8')

        # 创建邮件
        msg = MIMEMultipart('alternative' if html_body else 'mixed')
        msg['Subject'] = subject
        msg['From'] = self.config['username']
        msg['To'] = ', '.join(to)

        if cc:
            msg['Cc'] = ', '.join(cc)
        if bcc:
            pass  # BCC不添加到头部

        # 添加正文
        msg.attach(MIMEText(body, 'plain', 'utf-8'))
        if html_body:
            msg.attach(MIMEText(html_body, 'html', 'utf-8'))

        # 添加附件
        if attachments:
            for filepath in attachments:
                self._add_attachment(msg, filepath)

        # 收集所有收件人
        all_recipients = to + (cc or []) + (bcc or [])

        # 发送邮件
        try:
            context = ssl.create_default_context() if self.config.get('use_tls') else None

            with smtplib.SMTP(self.config['host'], self.config['port']) as server:
                if self.config.get('use_tls'):
                    server.starttls(context=context)
                server.login(self.config['username'], password)
                server.send_message(msg, from_addr=self.config['username'], to_addrs=all_recipients)

            return {
                "status": "success",
                "message": f"Email sent to {len(all_recipients)} recipient(s)"
            }

        except Exception as e:
            return {
                "status": "error",
                "message": f"Failed to send email: {str(e)}"
            }

    def _add_attachment(self, msg, filepath):
        """添加附件"""
        path = Path(filepath)
        if not path.exists():
            raise FileNotFoundError(f"Attachment not found: {filepath}")

        import mimetypes
        mime_type, _ = mimetypes.guess_type(str(path))
        if mime_type is None:
            mime_type = 'application/octet-stream'
        main_type, sub_type = mime_type.split('/', 1)

        with open(path, 'rb') as f:
            content = f.read()

        part = MIMEBase(main_type, sub_type)
        part.set_payload(content)
        encoders.encode_base64(part)
        part.add_header(
            'Content-Disposition',
            f'attachment; filename="{path.name}"'
        )
        msg.attach(part)

# 全局实例
_skill = EmailSkill()

# 导出函数 - SMTP
configure_smtp = _skill.configure_smtp
get_smtp_config = _skill.get_smtp_config
clear_smtp_config = _skill.clear_smtp_config
send_email = _skill.send_email

# 导出函数 - IMAP
configure_imap = _skill.configure_imap
get_imap_config = _skill.get_imap_config
clear_imap_config = _skill.clear_imap_config
list_folders = _skill.list_folders
select_folder = _skill.select_folder
search_emails = _skill.search_emails
fetch_message = _skill.fetch_message
mark_as_read = _skill.mark_as_read
delete_message = _skill.delete_message
get_unread_count = _skill.get_unread_count

if __name__ == "__main__":
    print("Email Skill Module (SMTP + IMAP)")
    print("Usage: from email_skill import send_email, configure_smtp, list_folders, ...")
