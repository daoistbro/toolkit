#!/usr/bin/env python3
"""
Email Skill CLI Tool
命令行邮件工具，用于测试和日常使用
"""

import sys
import json
from pathlib import Path
sys.path.insert(0, Path(__file__).parent.parent / 'scripts')
from email_skill import EmailSkill

def print_result(result):
    """格式化输出结果"""
    if result.get('status') == 'success':
        print(f"✅ {result['message']}")
    else:
        print(f"❌ {result.get('message', 'Unknown error')}")

def cmd_configure_smtp(args):
    """配置SMTP"""
    if len(args) < 5:
        print("用法: configure_smtp <host> <port> <username> <password> [use_tls=true|false]")
        return
    host = args[0]
    port = int(args[1])
    username = args[2]
    password = args[3]
    use_tls = args[4].lower() != 'false' if len(args) > 4 else True

    skill = EmailSkill()
    result = skill.configure_smtp(host, port, username, password, use_tls)
    print_result(result)

def cmd_configure_imap(args):
    """配置IMAP"""
    if len(args) < 3:
        print("用法: configure_imap <host> <port> [use_ssl=true|false]")
        return
    host = args[0]
    port = int(args[1])
    use_ssl = args[2].lower() != 'false' if len(args) > 2 else True

    skill = EmailSkill()
    result = skill.configure_imap(host, port, use_ssl=use_ssl)
    print_result(result)

def cmd_send(args):
    """发送邮件"""
    if len(args) < 3:
        print("用法: send <to> <subject> <body> [html_body] [attachments...]")
        return
    to = args[0].split(',')
    subject = args[1]
    body = args[2]
    html_body = args[3] if len(args) > 3 else None
    attachments = args[4:] if len(args) > 4 else []

    skill = EmailSkill()
    result = skill.send_email(to, subject, body, html_body, attachments)
    print_result(result)

def cmd_list_folders(args):
    """列出文件夹"""
    skill = EmailSkill()
    result = skill.list_folders()
    print_result(result)
    if result.get('status') == 'success':
        for folder in result['folders']:
            print(f"  📁 {folder}")

def cmd_search(args):
    """搜索邮件"""
    criteria = args[0] if args else 'ALL'
    folder = args[1] if len(args) > 1 else 'INBOX'
    skill = EmailSkill()
    result = skill.search_emails(criteria, folder)
    print_result(result)
    if result.get('status') == 'success':
        print(f"  Found {len(result['uids'])} messages")
        if result['uids']:
            print(f"  UIDs: {', '.join(result['uids'][:10])}")
            if len(result['uids']) > 10:
                print(f"  ... and {len(result['uids']) - 10} more")

def cmd_fetch(args):
    """获取邮件内容"""
    if not args:
        print("用法: fetch <uid> [folder=INBOX]")
        return
    uid = args[0]
    folder = args[1] if len(args) > 1 else 'INBOX'
    skill = EmailSkill()
    result = skill.fetch_message(uid, folder)
    if result.get('status') == 'success':
        msg = result['message']
        print(f"Subject: {msg.get('subject')}")
        print(f"From: {msg.get('from')}")
        print(f"Date: {msg.get('date')}")
        print(f"Body ({len(msg.get('body', ''))} chars):")
        print("-" * 40)
        print(msg.get('body', '')[:1000])
        if len(msg.get('body', '')) > 1000:
            print("... [truncated]")
        if msg.get('attachments'):
            print(f"\nAttachments: {len(msg['attachments'])}")
            for att in msg['attachments']:
                print(f"  📎 {att['filename']} ({att['size']} bytes)")
    else:
        print_result(result)

def cmd_unread(args):
    """获取未读数量"""
    folder = args[0] if args else 'INBOX'
    skill = EmailSkill()
    result = skill.get_unread_count(folder)
    print_result(result)

def cmd_mark_read(args):
    """标记已读"""
    if not args:
        print("用法: mark_read <uid> [folder=INBOX]")
        return
    uid = args[0]
    folder = args[1] if len(args) > 1 else 'INBOX'
    skill = EmailSkill()
    result = skill.mark_as_read(uid, folder)
    print_result(result)

def cmd_delete(args):
    """删除邮件"""
    if not args:
        print("用法: delete <uid> [folder=INBOX]")
        return
    uid = args[0]
    folder = args[1] if len(args) > 1 else 'INBOX'
    skill = EmailSkill()
    result = skill.delete_message(uid, folder)
    print_result(result)

def cmd_config_show(args):
    """显示当前配置"""
    skill = EmailSkill()
    smtp = skill.get_smtp_config()
    imap = skill.get_imap_config()
    print("Current configuration:")
    print(f"  SMTP: {json.dumps(smtp, indent=2) if smtp else '  Not configured'}")
    print(f"  IMAP: {json.dumps(imap, indent=2) if imap else '  Not configured'}")

def print_usage():
    print("""Email Skill CLI - 邮件操作命令行工具

用法: email_cli.py <command> [args...]

命令:
  configure_smtp <host> <port> <username> <password> [use_tls]
    配置SMTP服务器

  configure_imap <host> <port> [use_ssl]
    配置IMAP服务器

  send <to> <subject> <body> [html_body] [attachments...]
    发送邮件

  folders
    列出所有邮箱文件夹

  search [criteria=ALL] [folder=INBOX]
    搜索邮件

  fetch <uid> [folder=INBOX]
    获取邮件内容

  unread [folder=INBOX]
    获取未读邮件数

  mark_read <uid> [folder=INBOX]
    标记邮件为已读

  delete <uid> [folder=INBOX]
    删除邮件

  config_show
    显示当前配置

示例:
  email_cli.py configure_smtp smtp.gmail.com 587 user@gmail.com password true
  email_cli.py send "recipient@example.com" "测试" "邮件正文"
  email_cli.py folders
  email_cli.py search UNSEEN
""")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print_usage()
        sys.exit(1)

    cmd = sys.argv[1]
    args = sys.argv[2:]

    commands = {
        'configure_smtp': cmd_configure_smtp,
        'configure_imap': cmd_configure_imap,
        'send': cmd_send,
        'folders': cmd_list_folders,
        'list_folders': cmd_list_folders,
        'search': cmd_search,
        'fetch': cmd_fetch,
        'unread': cmd_unread,
        'mark_read': cmd_mark_read,
        'delete': cmd_delete,
        'config_show': cmd_config_show,
    }

    if cmd not in commands:
        print(f"Unknown command: {cmd}")
        print_usage()
        sys.exit(1)

    try:
        commands[cmd](args)
    except KeyboardInterrupt:
        print("\nInterrupted")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
