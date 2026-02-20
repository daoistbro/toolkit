#!/usr/bin/env python3
"""
自动备份脚本 - 备份重要文件和目录

用法:
    python3 auto-backup.py [源目录] [备份目标]

示例:
    python3 auto-backup.py ~/Documents ~/backups/documents
    python3 auto-backup.py /data/workspace /data/backups/workspace
"""

import os
import sys
import json
import shutil
import tarfile
from datetime import datetime
from pathlib import Path


def backup_directory(source, destination, compress=True):
    """
    备份目录

    Args:
        source: 源目录路径
        destination: 备份目标路径
        compress: 是否压缩备份

    Returns:
        dict: 备份结果
    """
    result = {
        'success': False,
        'source': str(source),
        'destination': str(destination),
        'timestamp': datetime.now().isoformat(),
        'files_copied': 0,
        'bytes_copied': 0,
        'error': None
    }

    try:
        # 检查源目录
        if not source.exists():
            result['error'] = f'源目录不存在: {source}'
            return result

        if not source.is_dir():
            result['error'] = f'源路径不是目录: {source}'
            return result

        # 创建备份目录
        destination.parent.mkdir(parents=True, exist_ok=True)

        # 复制目录
        if compress:
            # 压缩备份
            archive_name = f"{destination.name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.tar.gz"

            # 创建临时压缩包
            with tarfile.open(destination / archive_name, 'w:gz') as tar:
                for root, dirs, files in os.walk(source):
                    # 跳过备份目录本身
                    if 'backups' in root and 'auto-backup' in root:
                        continue

                    for file in files:
                        file_path = Path(root) / file
                        arcname = os.path.relpath(file_path, source)
                        tar.add(file_path, arcname=arcname)

            result['files_copied'] = 1
            result['bytes_copied'] = (destination / archive_name).stat().st_size
            result['compressed'] = True
            result['archive_path'] = str(destination / archive_name)

        else:
            # 直接复制
            for root, dirs, files in os.walk(source):
                # 跳过备份目录本身
                if 'backups' in root and 'auto-backup' in root:
                    continue

                relative_path = os.path.relpath(root, source)
                dest_dir = destination / relative_path
                dest_dir.mkdir(parents=True, exist_ok=True)

                for file in files:
                    src_file = os.path.join(root, file)
                    dst_file = dest_dir / file

                    # 复制文件
                    shutil.copy2(src_file, dst_file)
                    result['files_cipped'] += 1
                    result['bytes_copied'] += os.path.getsize(src_file)

        result['success'] = True

    except Exception as e:
        result['error'] = str(e)

    return result


def create_backup_config():
    """创建备份配置文件"""
    config = {
        'backups': [
            {
                'source': '/data/workspace',
                'destination': '/data/backups/workspace',
                'compress': True,
                'enabled': True
            },
            {
                'source': '/data/workspace/memory',
                'destination': '/data/backups/memory',
                'compress': True,
                'enabled': True
            },
            {
                'source': '/data/workspace/scripts',
                'destination': '/data/backups/scripts',
                'compress': True,
                'enabled': True
            }
        ],
        'schedule': {
            'auto_backup': False,
            'hour': 2,
            'minute': 0
        },
        'notifications': {
            'email': False,
            'discord': False
        }
    }

    config_path = Path.home() / '.config' / 'auto-backup' / 'config.json'
    config_path.parent.mkdir(parents=True, exist_ok=True)

    with open(config_path, 'w') as f:
        json.dump(config, f, indent=2)

    print(f"✅ 备份配置已创建: {config_path}")
    return config_path


def main():
    """主函数"""
    if len(sys.argv) < 2:
        print(__doc__)
        print("\n使用示例:")
        print("  python3 auto-backup.py [源目录] [备份目标]")
        sys.exit(1)

    source = Path(sys.argv[1])
    destination = Path(sys.argv[2]) if len(sys.argv) > 2 else source.parent / f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    print(f"🚀 开始备份: {source}")
    print(f"💾 目标: {destination}")
    print()

    result = backup_directory(source, destination)

    print(json.dumps(result, indent=2))

    if result['success']:
        print(f"\n✅ 备份成功！")
        print(f"   文件数: {result['files_copied']}")
        print(f"   大小: {result['bytes_copied'] / 1024 / 1024:.2f} MB")
    else:
        print(f"\n❌ 备份失败: {result['error']}")


if __name__ == '__main__':
    main()
