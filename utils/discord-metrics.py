#!/usr/bin/env python3
"""
Discord数据统计工具 - 分析Discord服务器活动

用法:
    python3 discord-metrics.py [日志文件路径]

示例:
    python3 discord-metrics.py ~/discord/logs/output.log
"""

import sys
import re
from datetime import datetime
from collections import defaultdict
from pathlib import Path


def parse_discord_logs(log_file):
    """
    解析Discord日志文件

    Args:
        log_file: 日志文件路径

    Returns:
        list: 解析出的消息列表
    """
    messages = []
    pattern = r'\[(?P<timestamp>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})\] (?P<level>\w+): (?P<content>.+)'

    try:
        with open(log_file, 'r', encoding='utf-8') as f:
            for line in f:
                match = re.match(pattern, line)
                if match:
                    messages.append({
                        'timestamp': datetime.strptime(match.group('timestamp'), '%Y-%m-%d %H:%M:%S'),
                        'level': match.group('level'),
                        'content': match.group('content')
                    })
    except FileNotFoundError:
        print(f"❌ 文件不存在: {log_file}")
        sys.exit(1)

    return messages


def analyze_messages(messages):
    """
    分析消息数据

    Args:
        messages: 消息列表

    Returns:
        dict: 分析结果
    """
    analysis = {
        'total_messages': len(messages),
        'by_level': defaultdict(int),
        'by_hour': defaultdict(int),
        'by_day': defaultdict(int),
        'longest_messages': [],
        'common_words': defaultdict(int)
    }

    for msg in messages:
        # 按级别统计
        analysis['by_level'][msg['level']] += 1

        # 按小时统计
        analysis['by_hour'][msg['timestamp'].hour] += 1

        # 按天统计
        analysis['by_day'][msg['timestamp'].date()] += 1

        # 找出最长的消息
        if len(msg['content']) > len(analysis['longest_messages'][0]['content']) if analysis['longest_messages'] else 0:
            analysis['longest_messages'] = [msg]

        # 统计常用词
        words = re.findall(r'\b\w+\b', msg['content'].lower())
        for word in words:
            if len(word) > 2:  # 忽略短词
                analysis['common_words'][word] += 1

    # 按长度排序最长的消息
    analysis['longest_messages'].sort(key=lambda x: len(x['content']), reverse=True)

    return analysis


def print_analysis(analysis):
    """
    打印分析结果

    Args:
        analysis: 分析结果
    """
    print("📊 Discord活动分析报告")
    print("=" * 50)
    print()

    print(f"总消息数: {analysis['total_messages']}")
    print()

    print("按级别:")
    for level, count in sorted(analysis['by_level'].items(), key=lambda x: x[1], reverse=True):
        print(f"  {level}: {count}")
    print()

    print("按小时:")
    for hour in sorted(analysis['by_hour'].keys()):
        print(f"  {hour:02d}:00 - {analysis['by_hour'][hour]} 条")
    print()

    print("按天:")
    for date in sorted(analysis['by_day'].keys()):
        print(f"  {date}: {analysis['by_day'][date]} 条")
    print()

    print("最长的5条消息:")
    for i, msg in enumerate(analysis['longest_messages'][:5], 1):
        print(f"  {i}. [{msg['timestamp'].strftime('%H:%M:%S')}]")
        print(f"     {msg['content'][:100]}...")
        print()

    print("常用词TOP 10:")
    for word, count in sorted(analysis['common_words'].items(), key=lambda x: x[1], reverse=True)[:10]:
        print(f"  {word}: {count}")
    print()

    print("平均消息长度: {:.2f} 字符".format(
        sum(len(msg['content']) for msg in messages) / len(messages) if messages else 0
    ))


def main():
    """主函数"""
    if len(sys.argv) < 2:
        print(__doc__)
        print("\n使用示例:")
        print("  python3 discord-metrics.py ~/discord/logs/output.log")
        sys.exit(1)

    log_file = Path(sys.argv[1])

    print(f"📂 读取日志: {log_file}")
    print()

    messages = parse_discord_logs(log_file)
    analysis = analyze_messages(messages)
    print_analysis(analysis)


if __name__ == '__main__':
    main()
