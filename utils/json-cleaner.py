#!/usr/bin/env python3
"""
JSON数据清理工具 - 清理和格式化JSON数据

用法:
    python3 json-cleaner.py [输入文件] [输出文件]

示例:
    python3 json-cleaner.py input.json output.json
    python3 json-cleaner.py input.json
"""

import sys
import json
from pathlib import Path


def clean_json_file(input_file, output_file=None):
    """
    清理JSON文件

    Args:
        input_file: 输入文件路径
        output_file: 输出文件路径（可选）

    Returns:
        dict: 清理后的数据
    """
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            data = json.load(f)

        # 清理JSON数据
        cleaned = json.dumps(data, indent=2, ensure_ascii=False)

        if output_file:
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(cleaned)
            print(f"✅ 已保存到: {output_file}")

        return data

    except json.JSONDecodeError as e:
        print(f"❌ JSON解析错误: {e}")
        return None
    except FileNotFoundError:
        print(f"❌ 文件不存在: {input_file}")
        return None


def main():
    """主函数"""
    if len(sys.argv) < 2:
        print(__doc__)
        print("\n使用示例:")
        print("  python3 json-cleaner.py input.json output.json")
        print("  python3 json-cleaner.py input.json")
        sys.exit(1)

    input_file = Path(sys.argv[1])
    output_file = Path(sys.argv[2]) if len(sys.argv) > 2 else None

    print(f"📂 读取: {input_file}")
    print()

    data = clean_json_file(input_file, output_file)

    if data:
        print(f"✅ 成功！")
        print(f"   数据类型: {type(data).__name__}")
        print(f"   键数量: {len(data) if isinstance(data, dict) else 'N/A'}")
        print(f"   数组长度: {len(data) if isinstance(data, list) else 'N/A'}")


if __name__ == '__main__':
    main()
