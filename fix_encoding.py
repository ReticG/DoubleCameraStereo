"""
编码修复脚本
修复Python脚本中的Unicode字符编码问题
"""

import os
import re
from pathlib import Path

def fix_unicode_characters(file_path):
    """修复文件中的Unicode字符"""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # 替换Unicode表情符号为ASCII文本
        replacements = {
            '[SUCCESS]': '[SUCCESS]',
            '[ERROR]': '[ERROR]',
            '[WARNING]': '[WARNING]',
            '[IMPORTANT]': '[IMPORTANT]',
            '[TODO]': '[TODO]',
            '[TARGET]': '[TARGET]',
            '[CHECKLIST]': '[CHECKLIST]',
            '[WRENCH]': '[FIX]',
            '[CHART]': '[STATS]',
            '[CELEBRATION]': '[CELEBRATION]',
            '[ROCKET]': '[ROCKET]',
            '[IDEA]': '[IDEA]',
            '[NOTE]': '[NOTE]',
            '[SEARCH]': '[SEARCH]',
            '[FAST]': '[FAST]',
            '[UPDATE]': '[UPDATE]',
            '[CHART_UP]': '[UP]',
            '[CHART_DOWN]': '[DOWN]',
            '[TOOL]': '[TOOL]',
            '[KEY]': '[KEY]',
            '[ALERT]': '[ALERT]',
            '[SAVE]': '[SAVE]',
            '[FOLDER]': '[FOLDER]',
            '[FILE]': '[FILE]',
            '[LINK]': '[LINK]',
            '[WEB]': '[WEB]',
            '[COMPUTER]': '[COMPUTER]',
            '[PHONE]': '[PHONE]',
            '[CAMERA]': '[CAMERA]',
            '[VIDEO]': '[VIDEO]',
            '[AUDIO]': '[AUDIO]',
            '[ANNOUNCE]': '[ANNOUNCE]',
            '[TEAM]': '[TEAM]',
            '[USER]': '[USER]',
            '[LOCK]': '[LOCK]',
            '[UNLOCK]': '[UNLOCK]',
            '[TIMER]': '[TIMER]',
            '[CALENDAR]': '[CALENDAR]',
            '[LOCATION]': '[LOCATION]',
            '[TARGET]': '[TARGET]',
            '[TROPHY]': '[TROPHY]',
            '[STAR]': '[STAR]',
            '[FIRE]': '[FIRE]',
            '[WATER]': '[WATER]',
            '[MOON]': '[MOON]',
            '[SUN]': '[SUN]',
            '[RAINBOW]': '[RAINBOW]',
            '[APPLE]': '[APPLE]',
            '[BALL]': '[BALL]',
            '[GAME]': '[GAME]',
            '[MUSIC]': '[MUSIC]',
            '[ART]': '[ART]',
            '[BOOKS]': '[BOOKS]',
            '[PENCIL]': '[PENCIL]',
            '[PIN]': '[PIN]',
            '[CLIP]': '[CLIP]',
            '[SCISSORS]': '[SCISSORS]',
            '[HAMMER]': '[HAMMER]',
            '[GEAR]': '[GEAR]',
            '[WRENCH]': '[WRENCH]',
            '[NUT]': '[NUT]',
            '[CHAIN]': '[CHAIN]',
            '[DIAMOND]': '[DIAMOND]',
            '[CARD]': '[CARD]',
            '[MONEY]': '[MONEY]',
            '[CASH]': '[CASH]',
            '[CHART_UP]': '[CHART_UP]',
            '[CHART_DOWN]': '[CHART_DOWN]',
            '[CHART]': '[CHART]',
            '[ABACUS]': '[ABACUS]',
            '[NUMBERS]': '[NUMBERS]',
            '[PLUS]': '[PLUS]',
            '[MINUS]': '[MINUS]',
            '[MULTIPLY]': '[MULTIPLY]',
            '[DIVIDE]': '[DIVIDE]',
            '[INFINITY]': '[INFINITY]',
            '[SHUFFLE]': '[SHUFFLE]',
            '[REPEAT]': '[REPEAT]',
            '[REPEAT_ONE]': '[REPEAT_ONE]',
            '[FAST_FORWARD]': '[FAST_FORWARD]',
            '[REWIND]': '[REWIND]',
            '[PAUSE]': '[PAUSE]',
            '[STOP]': '[STOP]',
            '[RECORD]': '[RECORD]',
            '[CLAPPER]': '[CLAPPER]',
            '[FINISH]': '[FINISH]',
            '[FLAG]': '[FLAG]',
            '[FLAGS]': '[FLAGS]',
            '[BLACK_FLAG]': '[BLACK_FLAG]',
            '[WHITE_FLAG]': '[WHITE_FLAG]',
            '[FLAG_SIMPLE]': '[FLAG_SIMPLE]',
            '[FLAG_FILLED]': '[FLAG_FILLED]',
            '[WHITE_FLAG]‍[RAINBOW]': '[RAINBOW_FLAG]',
            '[BLACK_FLAG]‍☠️': '[PIRATE_FLAG]',
            '[CHINA]': '[CHINA]',
            '[USA]': '[USA]',
            '[UK]': '[UK]',
            '[JAPAN]': '[JAPAN]',
            '[KOREA]': '[KOREA]',
            '[GERMANY]': '[GERMANY]',
            '[FRANCE]': '[FRANCE]',
            '[ITALY]': '[ITALY]',
            '[RUSSIA]': '[RUSSIA]',
            '[CANADA]': '[CANADA]',
            '[AUSTRALIA]': '[AUSTRALIA]',
            '[BRAZIL]': '[BRAZIL]',
            '[INDIA]': '[INDIA]',
            '[BLACK_FLAG]󠁧󠁢󠁥󠁮󠁧󠁿': '[ENGLAND]',
            '[BLACK_FLAG]󠁧󠁢󠁳󠁣󠁴󠁿': '[SCOTLAND]',
            '[BLACK_FLAG]󠁧󠁢󠁷󠁬󠁳󠁿': '[WALES]',
            '[EU]': '[EU]'
        }

        # 应用替换
        for unicode_char, ascii_replacement in replacements.items():
            content = content.replace(unicode_char, ascii_replacement)

        # 写回文件
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)

        print(f"[SUCCESS] 已修复: {file_path}")
        return True

    except Exception as e:
        print(f"[ERROR] 修复失败 {file_path}: {e}")
        return False

def find_python_files(directory):
    """查找所有Python文件"""
    python_files = []
    for root, dirs, files in os.walk(directory):
        for file in files:
            if file.endswith('.py'):
                python_files.append(os.path.join(root, file))
    return python_files

def main():
    """主函数"""
    project_root = Path(__file__).parent

    print("=" * 60)
    print("编码修复工具")
    print("=" * 60)

    # 查找所有Python文件
    python_files = find_python_files(project_root)

    print(f"找到 {len(python_files)} 个Python文件")

    # 修复每个文件
    fixed_count = 0
    for file_path in python_files:
        if fix_unicode_characters(file_path):
            fixed_count += 1

    print("=" * 60)
    print(f"修复完成: {fixed_count}/{len(python_files)} 个文件")
    print("=" * 60)

if __name__ == "__main__":
    main()