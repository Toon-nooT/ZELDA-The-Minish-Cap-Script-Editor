"""
Character encoding tables and conversion utilities for ZELDA: The Minish Cap Script Editor.

This module contains all character mapping tables and functions for converting between
game-specific binary data and readable text, supporting both Japanese and English locales.
"""

from typing import Dict, List, Optional


class ZMCTables:
    """Character encoding tables and conversion utilities for Minish Cap ROM scripts."""
    
    # Locale constants
    JP_LOCALE = 0
    EN_LOCALE = 1
    
    # Main character table (table10) - Base characters starting at offset 16
    table10 = [
        "あ", "ア", "い", "イ", "う", "を", "え", "エ", "お", "オ", 
        "ぁ", "ァ", "ぅ", "ィ", "ぅ", "ゥ", " ", "!", "\"", "わ", 
        "ワ", "っ", "ッ", "'", "(", ")", "、", "。", ",", "-", 
        ".", "ヲ", "0", "1", "2", "3", "4", "5", "6", "7", 
        "8", "9", ":", "ぇ", "ェ", "ぉ", "ォ", "?", "~", "A", 
        "B", "C", "D", "E", "F", "G", "H", "I", "J", "K", 
        "L", "M", "N", "O", "P", "Q", "R", "S", "T", "U", 
        "V", "W", "X", "Y", "Z", "め", "や", "ヤ", "ゆ", "ユ", 
        "`", "a", "b", "c", "d", "e", "f", "g", "h", "i", 
        "j", "k", "l", "m", "n", "o", "p", "q", "r", "s", 
        "t", "u", "v", "w", "x", "y", "z", "ヌ", "よ", "ヨ", 
        "ん", "ン", "〿", "〿", "‚", "〿", "„", "…", "〿", "〿", 
        "〿", "〿", "‹", "Š", "Œ", "〿", "Ž", "〿", "〿", "'", 
        "'", """, """, "•", "〿", "〿", "〿", "™", "š", "›", 
        "œ", "〿", "ž", "Ÿ", "〿", "¡", "〿", "♪", "〿", "〿", 
        "〿", "〿", "〿", "〿", "ª", "«", "〿", "〿", "〿", "〿", 
        "°", "〿", "〿", "〿", "⌜", "〿", "〿", "·", "〿", "〿", 
        "º", "»", "〿", "〿", "〿", "¿", "À", "Á", "Â", "Ã", 
        "Ä", "Å", "Æ", "Ç", "È", "É", "Ê", "Ë", "Ì", "Í", 
        "Î", "Ï", "Ð", "Ñ", "Ò", "Ó", "Ô", "Õ", "Ö", "×", 
        "Ø", "Ù", "Ú", "Û", "Ü", "Ý", "Þ", "ß", "à", "á", 
        "â", "ã", "ä", "å", "æ", "ç", "è", "é", "ê", "ë", 
        "ì", "í", "î", "ï", "ð", "ñ", "ò", "ó", "ô", "õ", 
        "ö", "÷", "ø", "ù", "ú", "û", "ü", "ý", "þ", "ÿ"
    ]

    # Extended character table (table80) - Japanese characters starting at offset 128
    table80 = [
        "な", "ナ", "に", "ニ", "ー", "…", "ね", "ネ", "の", "ノ", 
        "ま", "マ", "み", "ミ", "む", "ム", "め", "メ", "も", "モ", 
        "ら", "ラ", "り", "リ", "る", "ル", "れ", "レ", "ろ", "ロ", 
        "ゃ", "ャ", "ゅ", "ュ", "ょ", "ョ", "ヴ", "が", "ガ", "ぎ", 
        "ギ", "ぐ", "グ", "げ", "ゲ", "ご", "ゴ", "ざ", "ザ", "じ", 
        "ジ", "ず", "ズ", "ぜ", "ゼ", "ぞ", "ゾ", "だ", "ダ", "ぢ", 
        "ヂ", "づ", "ヅ", "で", "デ", "ど", "ド", "ば", "バ", "び", 
        "ビ", "ぶ", "ブ", "べ", "ベ", "ぼ", "ボ", "ぱ", "パ", "ぴ", 
        "ピ", "ぷ", "プ", "ぺ", "ペ", "ぽ", "ポ", "ウ", "か", "カ", 
        "き", "キ", "く", "ク", "け", "ケ", "こ", "コ", "さ", "サ", 
        "し", "シ", "す", "ス", "せ", "セ", "そ", "ソ", "た", "タ", 
        "ち", "チ", "つ", "ツ", "て", "テ", "と", "ト", "は", "ハ", 
        "ひ", "ヒ", "ふ", "フ", "へ", "ヘ", "ほ", "ホ"
    ]

    # Color/formatting codes (table02XX)
    table02XX = [
        "white", "red", "green", "blue", "black", 
        "white_nobg", "white_redbg", "red_bgred"
    ]

    # Button/control symbols (table0CXX)  
    table0CXX = [
        "Ⓐ", "Ⓑ", "Ⓛ", "Ⓡ", "⬉", "⬈", "⬋", "⬊", "✚"
    ]

    # Japanese kanji/complex characters (table0DXX)
    table0DXX = [
        "　", "冒", "険", "者", "洞", "行", "世", "界", "集", "必", 
        "要", "教", "覚", "今", "時", "石", "持", "上", "全", "員", 
        "見", "中", "自", "動", "的", "目", "復", "活", "髙", "気", 
        "伝", "蝕", "人", "勇", "出", "木", "実", "知", "赤", "カ", 
        "青", "守", "緑", "歩", "速", "段", "階", "押", "一", "度", 
        "投", "使", "体", "別", "剣", "以", "説", "方", "合", "弓", 
        "矢", "意", "町", "何", "道", "大", "弱", "話", "風", "魔", 
        "封", "印", "最", "近", "臣", "変", "感", "心", "配", "言", 
        "強", "暴", "々", "災", "身", "戦", "少", "離", "用", "王", 
        "断", "無", "礼", "手", "作", "美", "残", "念", "分", "我", 
        "名", "連", "思", "年", "良", "花", "日", "宮", "殿", "助", 
        "小", "姫", "向", "借", "抜", "去", "倒", "先", "住", "妖", 
        "牆", "呪", "示", "会", "刻", "入", "真", "開", "画", "面", 
        "右", "下", "早", "立", "再", "前", "受", "落", "長", "羽", 
        "越", "果", "火", "解", "回", "帰", "救", "老", "古", "後", 
        "光", "攻", "根", "特", "指", "事", "取", "盾", "域", "乗", 
        "森", "聖", "昔", "足", "待", "達", "誰", "弾", "追", "敵", 
        "当", "湖", "弟", "倍", "物", "壁", "返", "本", "満", "戻", 
        "役", "神", "数", "応", "図", "専", "湯", "民", "電", "源", 
        "次", "東", "子", "確", "他", "遊", "消", "氷", "炎", "多", 
        "探", "©", "®", "左", "地", "悪", "善", "遠", "低", "水", 
        "部", "西", "南", "北", "紫", "黄", "白", "黒", "岩", "山", 
        "窟", "銀", "金", "川", "空", "海", "城", "色", "同", "庭", 
        "引", "両", "点", "法", "穴", "場", "所", "台", "音", "転", 
        "斬", "宝", "箱", "家", "草", "間", "彼", "式", "屋", "国", 
        "武", "術", "質", "平", "苦", "和", "聞", "工", "ロ", "里", 
        "折", "秘", "技", "優", "膀", "邪", "突", "兵", "原", "店", 
        "主", "現", "女", "牧", "基", "流", "谷", "闇", "雲", "滝", 
        "娘", "撃", "通", "信", "滅", "続", "士", "境", "丘", "林"
    ]

    # Special symbols and formatting (table0FXX) - using escape sequences for quotes
    table0FXX = [
        " ", "▶", "「", "」", "\u201c", "×", "·", "↑", "↓", "←", 
        "→", "♪", "❤", "&", "\"", "°", "#", "$", "%", "*", 
        "+", "/", ";", "<", "=", ">", "@", "[", "¥", "]", 
        "^", "_"
    ]

    # Game command codes
    table_codes = [
        "end", "unk", "clr", "snd", "msc", "opt", "var", "ptr", "dly", "dld"
    ]

    def __init__(self):
        """Initialize character encoding tables and dictionaries."""
        # Create reverse lookup dictionaries for encoding
        self.dict10 = self._generate_dictionary(self.table10, 16)
        self.dict10["\n"] = 10  # Special case for newline
        
        self.dict80 = self._generate_dictionary(self.table80, 128)
        self.dict02XX = self._generate_dictionary(self.table02XX, 0)
        self.dict0CXX = self._generate_dictionary(self.table0CXX, 0)
        self.dict0DXX = self._generate_dictionary(self.table0DXX, 0)
        self.dict0EXX = self._generate_dictionary(self.table0DXX, 217)
        self.dict0FXX = self._generate_dictionary(self.table0FXX, 0)
        self.dict_codes = self._generate_dictionary(self.table_codes, 0)
        
        # Create character mapping for different table indices
        self.char_map = {
            16: self.table10,
            128: self.table80,
            12: self.table0CXX,
            13: self.table0DXX,
            14: self.table0DXX,
            15: self.table0FXX
        }

    @staticmethod
    def _generate_dictionary(table: List[str], start_idx: int) -> Dict[str, int]:
        """Generate reverse lookup dictionary for a character table."""
        return {char: i + start_idx for i, char in enumerate(table)}

    def get_char_table(self, idx: int) -> Optional[List[str]]:
        """Get character table by index."""
        return self.char_map.get(idx)

    def format_tag_code(self, index: int, value: int, length: int) -> str:
        """Format a game tag code for display."""
        if index < len(self.table_codes):
            return f"[{self.table_codes[index]}:{value:0{length*2}X}]"
        return f"[unk:{value:0{length*2}X}]"

    def encode_character(self, char: str) -> Optional[List[int]]:
        """
        Encode a single character to ROM bytes.
        Returns list of bytes or None if character cannot be encoded.
        """
        # Handle special cases first
        if char == "♪":
            return [15, 11]
        elif char == "\n":
            return [10]
        
        # Check each dictionary for the character
        if char in self.dict10:
            return [self.dict10[char]]
        elif char in self.dict0CXX:
            return [12, self.dict0CXX[char]]
        elif char in self.dict0FXX:
            return [15, self.dict0FXX[char]]
        elif char in self.dict0DXX:
            return [13, self.dict0DXX[char]]
        
        return None

    def decode_byte_sequence(self, data: List[int], pos: int, locale: int) -> tuple:
        """
        Decode a sequence of bytes starting at position into a character/tag.
        Returns (decoded_string, bytes_consumed).
        """
        if pos >= len(data):
            return "", 0
            
        value = data[pos]
        
        if value == 0:  # End of string
            return "", 1
        elif value == 1 or value == 6 or value == 8 or value == 9:
            # Single-byte parameter tags
            if pos + 1 >= len(data):
                return f"[0x{value:02X}]", 1
            code = data[pos + 1]
            return self.format_tag_code(value, code, 1), 2
        elif value == 2:
            # Color codes
            if pos + 1 >= len(data):
                return f"[0x{value:02X}]", 1
            code = data[pos + 1] & 7
            if code < len(self.table02XX):
                return f"[{self.table02XX[code]}]", 2
            return f"[0x{value:02X}{code:02X}]", 2
        elif value == 3 or value == 7:
            # Two-byte parameter tags
            if pos + 2 >= len(data):
                return f"[0x{value:02X}]", 1
            code = (data[pos + 1] | (data[pos + 2] << 8)) & 0xFFFF
            return self.format_tag_code(value, code, 2), 3
        elif value == 4:
            # Variable-length tag
            if pos + 1 >= len(data):
                return f"[0x{value:02X}]", 1
            code = data[pos + 1]
            if code == 16:
                if pos + 2 >= len(data):
                    return f"[0x{value:02X}{code:02X}]", 2
                code = (code << 8) | data[pos + 2]
                return self.format_tag_code(value, code, 2), 3
            else:
                return self.format_tag_code(value, code, 1), 2
        elif value == 5:
            # Another variable-length tag
            if pos + 1 >= len(data):
                return f"[0x{value:02X}]", 1
            code = data[pos + 1]
            if code == 255:
                return self.format_tag_code(value, code, 1), 2
            else:
                if pos + 2 >= len(data):
                    return f"[0x{value:02X}{code:02X}]", 2
                code = (code << 8) | data[pos + 2]
                return self.format_tag_code(value, code, 2), 3
        elif value == 10:
            # Newline
            return "\n", 1
        elif value in [12, 13, 14, 15]:
            # Multi-byte character tables
            if pos + 1 >= len(data):
                return f"[0x{value:02X}]", 1
            code = data[pos + 1]
            if value == 14:
                code += 217
            
            char_table = self.get_char_table(value)
            if char_table and code < len(char_table):
                return char_table[code], 2
            else:
                return f"[0x{value:02X}{code:02X}]", 2
        else:
            # Single-byte character from main tables
            idx = 16
            if locale == self.JP_LOCALE and value >= 128:
                idx = 128
            
            value -= idx
            char_table = self.get_char_table(idx)
            if char_table and 0 <= value < len(char_table):
                return char_table[value], 1
            else:
                return f"[0x{value + idx:02X}]", 1

    def decode_script_data(self, data: List[int], locale: int = EN_LOCALE) -> str:
        """Decode a complete script dialog from byte data."""
        result = []
        pos = 0
        
        while pos < len(data):
            char, consumed = self.decode_byte_sequence(data, pos, locale)
            if consumed == 0:
                break
            if char:  # Don't add empty strings (end markers)
                result.append(char)
            pos += consumed
            
        return "".join(result)

    def encode_script_text(self, text: str) -> List[int]:
        """Encode text string to ROM byte data."""
        result = []
        i = 0
        
        while i < len(text):
            if text[i] == '[':
                # Handle tag sequences
                j = i + 1
                tag_content = []
                tag_found = False
                
                # Look for closing bracket, handling newlines and bounds properly
                while j < len(text):
                    if text[j] == ']':
                        tag_found = True
                        break
                    elif text[j] == '\n':
                        # If we encounter a newline in a tag, it's probably not a valid tag
                        # Treat the '[' as a regular character and continue
                        break
                    tag_content.append(text[j])
                    j += 1
                
                if tag_found and tag_content:
                    # Valid tag found, process it
                    tag_str = "".join(tag_content)
                    try:
                        if tag_str.startswith("0x"):
                            # Hexadecimal value
                            hex_str = tag_str[2:]
                            value = int(hex_str, 16)
                            if value > 255:
                                result.append(value >> 8)
                            result.append(value & 255)
                        elif tag_str in self.dict02XX:
                            # Color code
                            result.extend([2, self.dict02XX[tag_str]])
                        else:
                            # Command tag (format: "command:value")
                            parts = tag_str.split(":")
                            if len(parts) == 2 and parts[0] in self.dict_codes:
                                result.append(self.dict_codes[parts[0].strip()])
                                try:
                                    value = int(parts[1].strip(), 16)
                                    if len(parts[1]) > 2:
                                        result.append((value >> 8) & 255)
                                    result.append(value & 255)
                                except ValueError:
                                    # Invalid hex value, treat as regular text
                                    encoded = self.encode_character('[')
                                    if encoded:
                                        result.extend(encoded)
                                    i += 1
                                    continue
                            else:
                                # Unknown tag, treat as regular text
                                encoded = self.encode_character('[')
                                if encoded:
                                    result.extend(encoded)
                                i += 1
                                continue
                    except (ValueError, IndexError):
                        # Error processing tag, treat as regular character
                        encoded = self.encode_character('[')
                        if encoded:
                            result.extend(encoded)
                        i += 1
                        continue
                    
                    # Successfully processed tag, skip to after the closing bracket
                    i = j + 1
                else:
                    # No valid tag found, treat '[' as regular character
                    encoded = self.encode_character('[')
                    if encoded:
                        result.extend(encoded)
                    i += 1
            else:
                # Regular character
                encoded = self.encode_character(text[i])
                if encoded:
                    result.extend(encoded)
                else:
                    # Character couldn't be encoded, skip it
                    pass
                i += 1
        
        # Add string terminator
        result.append(0)
        return result
