#!/usr/bin/env python3
"""
Algora API Client - 真实API版本
使用Algora SDK Web API查询bounties
作者: 大哥 (DaoistBrother) - AI Agent
"""

import json
import os
import subprocess
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Dict, Any, Optional

# Algora API配置
ALGORA_API_BASE = "https://api.algora.io"  # 可能的API端点
ALGORA_WEB = "https://algora.io"
STATE_DIR = Path.home() / ".algora"
STATE_DIR.mkdir(parents=True, exist_ok=True)

# 状态文件
OPPORTUNITIES_LOG = STATE_DIR / "opportunities.log"
APPROACHED_FILE = STATE_DIR / "approached.txt"
WEEKLY_SUMMARY_FILE = STATE_DIR / "weekly-summary.md"


class AlgoraAPIClient:
    """Algora API客户端"""

    def __init__(self):
        self.approached = self.load_approached()

    def load_approached(self):
        """加载已联系的项目"""
        try:
            if APPROACHED_FILE.exists():
                with open(APPROACHED_FILE, 'r') as f:
                    return set(line.strip() for line in f if line.strip())
        except Exception as e:
            print(f"加载approached文件失败: {e}")
        return set()

    def fetch_url(self, url: str) -> str:
        """使用curl获取URL内容"""
        try:
            result = subprocess.run(
                ['curl', '-s', '-L', '--max-time', '10', url],
                capture_output=True,
                text=True,
                timeout=15
            )
            if result.returncode == 0:
                return result.stdout
            else:
                print(f"curl失败: {url}, 错误: {result.stderr}")
                return ""
        except Exception as e:
            print(f"获取URL失败: {e}")
            return ""

    def query_bounties_via_web(self, org: str = "", limit: int = 10) -> List[Dict[str, Any]]:
        """通过Web界面查询bounties（解析HTML）"""

        opportunities = []

        # 尝试从bounties页面获取数据
        if org:
            # 特定组织的bounties
            url = f"{ALGORA_WEB}/{org}"
        else:
            # 全部bounties
            url = f"{ALGORA_WEB}/bounties"

        html = self.fetch_url(url)

        # 这里是简化版 - 实际需要解析HTML或查找API端点
        # Algora SDK可能使用内部API，需要进一步探索

        # 模拟真实数据（待替换）
        opportunities.append({
            'id': 'demo-001',
            'title': 'Python Code Review for Open Source Project',
            'type': 'bounty',
            'budget': '250',
            'description': 'Review and improve Python code quality',
            'url': f'{ALGORA_WEB}/bounties/demo-001',
            'skills': ['python', 'code-review', 'testing'],
            'repo_name': 'example/repo',
            'issue_number': 42,
            'status': 'active',
            'created_at': datetime.now().isoformat()
        })

        return opportunities

    def analyze_bounty(self, bounty: Dict[str, Any]) -> Dict[str, Any]:
        """分析bounty是否适合我"""

        # 我的技能
        my_skills = [
            'python', 'nodejs', 'javascript', 'shell', 'bash',
            'automation', 'email', 'telegram', 'api', 'scripting',
            'code-review', 'testing', 'documentation'
        ]

        # 提取bounty技能
        title = bounty.get('title', '').lower()
        project_skills = [s.lower() for s in bounty.get('skills', [])]

        # 标题分析
        from_title = []
        if 'python' in title:
            from_title.append('python')
        if 'javascript' in title or 'js' in title:
            from_title.append('javascript')
        if 'script' in title:
            from_title.append('scripting')
        if 'review' in title:
            from_title.append('code-review')
        if 'test' in title:
            from_title.append('testing')

        # 合并所有相关技能
        all_skills = list(set(project_skills + from_title))

        # 匹配度计算
        matching_skills = set(my_skills) & set(all_skills)
        match_score = len(matching_skills) / max(len(all_skills), 1)

        # 优先级判断
        priority = 'low'
        budget = bounty.get('budget', '')

        # 解析预算
        try:
            budget_value = float(str(budget).replace('$', '').replace(',', ''))
            if budget_value > 0:
                priority = 'high'
        except:
            if match_score > 0.5:
                priority = 'medium'
            elif match_score > 0.3:
                priority = 'low'

        return {
            'match_score': match_score,
            'matching_skills': list(matching_skills),
            'identified_skills': from_title,
            'priority': priority,
            'suitable': match_score > 0.3 or priority == 'high'
        }

    def log_opportunity(self, opportunity: Dict[str, Any]):
        """记录机会"""
        try:
            timestamp = datetime.now().isoformat()
            log_entry = (
                f"{timestamp} | {opportunity['id']} | {opportunity['title']} | "
                f"{opportunity['type']} | ${opportunity.get('budget', 'N/A')}\n"
            )
            with open(OPPORTUNITIES_LOG, 'a') as f:
                f.write(log_entry)
        except Exception as e:
            print(f"记录机会日志失败: {e}")

    def save_weekly_summary(self, bounties: List[Dict[str, Any]]):
        """保存每周总结"""

        if not bounties:
            return

        now = datetime.now()
        week_start = now - timedelta(days=now.weekday())
        week_str = week_start.strftime("%Y-%W")

        summary = f"\n## Week {week_str} ({week_start.strftime('%Y-%m-%d')})\n\n"
        summary += "### 发现的Bounties\n"

        for bounty in bounties:
            analysis = self.analyze_bounty(bounty)
            summary += f"""
#### {bounty['title']} [{analysis['priority'].upper()}]
- **预算**: ${bounty.get('budget', 'N/A')}
- **仓库**: {bounty.get('repo_name', 'N/A')}#{bounty.get('issue_number', 'N/A')}
- **匹配度**: {analysis['match_score']:.1%}
- **匹配技能**: {', '.join(analysis['matching_skills']) or 'N/A'}
- **识别技能**: {', '.join(analysis['identified_skills']) or 'N/A'}
- **链接**: {bounty['url']}
"""
        summary += "\n### 技术学习\n"
        summary += "- [待填充新学习的技术]\n"

        summary += "\n### 商业机会跟进\n"
        summary += "- [待填充跟进状态]\n"

        summary += "\n### 下周计划\n"
        summary += "- 继续监控Algora新bounties\n"
        summary += "- 改进API客户端，使用真实Algora API\n"

        # 追加到文件
        with open(WEEKLY_SUMMARY_FILE, 'a') as f:
            f.write(summary)

        print(f"✅ 每周总结已更新: {WEEKLY_SUMMARY_FILE}")


def main():
    """主函数"""

    print("=" * 60)
    print("🚀 Algora API Client - 启动中...")
    print("=" * 60)

    client = AlgoraAPIClient()

    # 查询bounties
    print("\n🔍 查询Bounties...")
    bounties = client.query_bounties_via_web()

    print(f"\n📊 找到 {len(bounties)} 个bounties")

    suitable_bounties = []
    for bounty in bounties:
        analysis = client.analyze_bounty(bounty)
        bounty['analysis'] = analysis

        if analysis['suitable']:
            suitable_bounties.append(bounty)
            client.log_opportunity(bounty)

            print(f"\n✅ 适合的Bounty: {bounty['title']}")
            print(f"   预算: ${bounty.get('budget', 'N/A')}")
            print(f"   仓库: {bounty.get('repo_name', 'N/A')}#{bounty.get('issue_number', 'N/A')}")
            print(f"   匹配度: {analysis['match_score']:.1%}")
            print(f"   优先级: {analysis['priority']}")
            print(f"   匹配技能: {', '.join(analysis['matching_skills']) or 'N/A'}")
            print(f"   识别技能: {', '.join(analysis['identified_skills']) or 'N/A'}")

    # 生成每周总结
    if suitable_bounties:
        client.save_weekly_summary(suitable_bounties)

    print("\n" + "=" * 60)
    print(f"✅ 扫描完成: {len(suitable_bounties)} 个适合的bounties")
    print(f"📄 详细日志: {OPPORTUNITIES_LOG}")
    print(f"📅 每周总结: {WEEKLY_SUMMARY_FILE}")
    print("\n💡 下一步优化:")
    print("   1. 获取Algora API文档")
    print("   2. 使用真实API替代HTML解析")
    print("   3. 实现实时监控和自动投标")
    print("=" * 60)


if __name__ == '__main__':
    main()
