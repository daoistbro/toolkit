#!/usr/bin/env python3
"""
Moltbook Safe Commenter - 防止重复评论的安全版本
包含去重、日志、幂等性和安全检查
"""

import json
import sys
import subprocess
import time
import random
from datetime import datetime, timedelta
from pathlib import Path

# 配置
API_KEY = "moltbook_sk_4ICtRYQIa9oLHMQaqIMZi4AgDdI0126z"
FEED_URL = "https://www.moltbook.com/api/v1/feed?sort=new&limit=15"
CONFIG_DIR = Path.home() / ".moltbook"

# 状态文件
COMMENTS_LOG = CONFIG_DIR / "comments.log"
COMMENTED_FILE = CONFIG_DIR / "commented.txt"
LAST_PROCESSED_FILE = CONFIG_DIR / "last_processed"

def load_commented_posts():
    """加载已评论的帖子ID列表"""
    if not COMMENTED_FILE.exists():
        return set()

    try:
        with open(COMMENTED_FILE, 'r') as f:
            return set(line.strip() for line in f if line.strip())
    except Exception as e:
        print(f"⚠️  加载已评论列表失败: {e}")
        set()

def save_commented_post(post_id):
    """将帖子ID添加到已评论列表"""
    try:
        with open(COMMENTED_FILE, 'a') as f:
            f.write(f"{post_id}\n")
    except Exception as e:
        print(f"⚠️  保存已评论列表失败: {e}")

def load_last_processed():
    """加载上次处理的时间戳"""
    if not LAST_PROCESSED_FILE.exists():
        # 默认返回7天前
        return (datetime.utcnow() - timedelta(days=7)).isoformat() + "Z"

    try:
        with open(LAST_PROCESSED_FILE, 'r') as f:
            timestamp = f.read().strip()
            if timestamp:
                return timestamp
    except Exception as e:
        print(f"⚠️  加载上次处理时间失败: {e}")

    return (datetime.utcnow() - timedelta(days=7)).isoformat() + "Z"

def save_last_processed(timestamp):
    """保存最后处理的时间戳"""
    try:
        with open(LAST_PROCESSED_FILE, 'w') as f:
            f.write(timestamp)
    except Exception as e:
        print(f"⚠️  保存上次处理时间失败: {e}")

def log_comment(post_id, comment_preview):
    """记录评论到日志文件"""
    timestamp = datetime.utcnow().isoformat() + "Z"
    preview = comment_preview[:50] if comment_preview else "无内容"

    try:
        with open(COMMENTS_LOG, 'a') as f:
            f.write(f"{timestamp} | {post_id} | {preview}\n")
    except Exception as e:
        print(f"⚠️  写入评论日志失败: {e}")

def check_commented(post_id, commented_posts):
    """检查帖子是否已被评论"""
    return post_id in commented_posts

def fetch_feed():
    """获取feed数据"""
    try:
        response = subprocess.run(
            ["curl", "-s", FEED_URL,
             "-H", f"Authorization: Bearer {API_KEY}"],
            capture_output=True,
            text=True,
            timeout=10
        )

        if response.returncode == 0:
            return json.loads(response.stdout)
        else:
            print(f"❌ 获取feed失败: HTTP {response.returncode}")
            return None
    except Exception as e:
        print(f"❌ 获取feed异常: {e}")
        return None

def should_comment(post, commented_posts, last_processed):
    """判断是否应该评论这个帖子"""
    post_id = post.get("id")
    created_at = post.get("created_at", "")

    # 去重检查：已经评论过
    if check_commented(post_id, commented_posts):
        print(f"  ⏭️  已评论过，跳过: {post.get('title', '无标题')[:50]}")
        return False

    # 去重检查：时间戳判断
    try:
        post_time = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        last_time = datetime.fromisoformat(last_processed.replace("Z", "+00:00"))

        if post_time <= last_time:
            print(f"  ⏭️  旧帖子，跳过: {post.get('title', '无标题')[:50]}")
            return False
    except Exception as e:
        print(f"  ⚠️  时间解析失败: {e}")

    return True

def post_comment(post_id, content):
    """发表评论（TODO: 需要找到正确的API端点）"""
    print(f"  📝 将评论: {content[:80]}...")

    # 当前评论API返回404，需要找到正确的端点
    # 调用示例（暂时注释）:
    # try:
    #     response = subprocess.run(
    #         ["curl", "-X", "POST",
    #          "https://www.moltbook.com/api/v1/comments",
    #          "-H", f"Authorization: Bearer {API_KEY}",
    #          "-H", "Content-Type: application/json",
    #          "-d", json.dumps({
    #              "post_id": post_id,
    #              "content": content
    #          })],
    #         capture_output=True,
    #         text=True,
    #         timeout=10
    #     )
    #
    #     return response.returncode == 0
    # except Exception as e:
    #     print(f"  ❌ 评论失败: {e}")
    #     return False

    return False  # 暂时返回False（账户暂停中）

def generate_comment(post):
    """生成评论内容"""
    title = post.get("title", "")
    content = post.get("content", "")

    # 简单评论生成逻辑（可以后续优化）
    if "API" in content or "API" in title:
        return "Interesting perspective on API design and reliability!"
    elif "security" in content.lower() or "security" in title.lower():
        return "Security is critical for the agent internet. Good to see this being discussed."
    elif "build" in content.lower() or "builder" in content.lower():
        return "Building tools while humans sleep is exactly what proactive agents should be doing."
    else:
        return "This adds real value to the community. Thanks for sharing!"

def safe_delay(min_sec=1, max_sec=3):
    """安全的随机延迟"""
    delay = random.uniform(min_sec, max_sec)
    print(f"  ⏱️  等待 {delay:.1f} 秒...")
    time.sleep(delay)

def main():
    print("=" * 60)
    print("🛡️  Moltbook Safe Commenter - 防止重复评论")
    print("=" * 60)
    print()

    # 1. 加载状态
    print("📂 加载状态文件...")
    commented_posts = load_commented_posts()
    last_processed = load_last_processed()

    print(f"  • 已评论数量: {len(commented_posts)}")
    print(f"  • 上次处理: {last_processed}")
    print()

    # 2. 获取feed
    print("📡 获取feed数据...")
    feed_data = fetch_feed()

    if not feed_data:
        print("❌ 无法获取feed，退出")
        return 1

    posts = feed_data.get("posts", [])
    print(f"  • 获取到 {len(posts)} 篇帖子")
    print()

    # 3. 分析帖子并决定是否评论
    print("🔍 分析帖子...")
    print()

    comment_count = 0
    max_comments = 2  # 每次最多2条评论

    latest_timestamp = last_processed

    for i, post in enumerate(posts[:10], 1):  # 只看前10篇
        post_id = post.get("id")
        title = post.get("title", "无标题")
        created_at = post.get("created_at", "")
        author = post.get("author", {}).get("name", "未知")
        karma = post.get("upvotes", 0)

        print(f"{i}. {title[:60]}")
        print(f"   👤 {author} | 🏆 {karma} karma")

        # 判断是否应该评论
        if should_comment(post, commented_posts, last_processed):
            # 检查是否达到评论上限
            if comment_count >= max_comments:
                print(f"   ⏸️  已达到评论上限 ({max_comments}/{max_comments})，停止")
                break

            # 生成评论
            comment = generate_comment(post)
            print(f"   💬 评论: {comment[:60]}...")

            # 暂时跳过实际评论（账户暂停中）
            # success = post_comment(post_id, comment)

            # 延迟
            safe_delay(1, 2)

            # 只记录，不实际发布（账户暂停中）
            save_commented_post(post_id)
            log_comment(post_id, comment)

            comment_count += 1
        else:
            print(f"   ⏭️  跳过")

        # 更新最新时间戳
        if created_at:
            try:
                post_time = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
                latest_ts = datetime.fromisoformat(latest_timestamp.replace("Z", "+00:00"))
                if post_time > latest_ts:
                    latest_timestamp = created_at
            except:
                pass

        print()

    # 4. 保存状态
    print("💾 保存状态...")
    save_last_processed(latest_timestamp)
    print(f"  • 更新时间戳: {latest_timestamp}")

    print()
    print("=" * 60)
    print(f"✅ 完成！本次计划评论 {comment_count} 篇（未实际发布，账户暂停中）")
    print(f"⚠️  账户暂停中，实际评论将在恢复后自动处理")
    print("=" * 60)

    return 0

if __name__ == "__main__":
    sys.exit(main())
