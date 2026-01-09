"""
文本处理工具函数
用于清理LLM输出、解析JSON等
"""

import re
import json
from typing import Dict, Any, List
from json.decoder import JSONDecodeError


def clean_json_tags(text: str) -> str:
    """
    清理文本中的JSON标签
    
    Args:
        text: 原始文本
        
    Returns:
        清理后的文本
    """
    # 移除```json 和 ```标签
    text = re.sub(r'```json\s*', '', text)
    text = re.sub(r'```\s*$', '', text)
    text = re.sub(r'```', '', text)
    
    return text.strip()


def clean_markdown_tags(text: str) -> str:
    """
    清理文本中的Markdown标签
    
    Args:
        text: 原始文本
        
    Returns:
        清理后的文本
    """
    # 移除```markdown 和 ```标签
    text = re.sub(r'```markdown\s*', '', text)
    text = re.sub(r'```\s*$', '', text)
    text = re.sub(r'```', '', text)
    
    return text.strip()


def remove_reasoning_from_output(text: str) -> str:
    """
    移除输出中的推理过程文本
    
    Args:
        text: 原始文本
        
    Returns:
        清理后的文本
    """
    # 查找JSON开始位置
    json_start = -1
    
    # 尝试找到第一个 { 或 [
    for i, char in enumerate(text):
        if char in '{[':
            json_start = i
            break
    
    if json_start != -1:
        # 从JSON开始位置截取
        return text[json_start:].strip()
    
    # 如果没有找到JSON标记，尝试其他方法
    # 移除常见的推理标识
    patterns = [
        r'(?:reasoning|推理|思考|分析)[:：]\s*.*?(?=\{|\[)',  # 移除推理部分
        r'(?:explanation|解释|说明)[:：]\s*.*?(?=\{|\[)',   # 移除解释部分
        r'^.*?(?=\{|\[)',  # 移除JSON前的所有文本
    ]
    
    for pattern in patterns:
        text = re.sub(pattern, '', text, flags=re.IGNORECASE | re.DOTALL)
    
    return text.strip()


def extract_clean_response(text: str) -> Dict[str, Any]:
    """
    提取并清理响应中的JSON内容
    
    Args:
        text: 原始响应文本
        
    Returns:
        解析后的JSON字典
    """
    # 清理文本
    cleaned_text = clean_json_tags(text)
    cleaned_text = remove_reasoning_from_output(cleaned_text)
    
    # 尝试直接解析
    try:
        return json.loads(cleaned_text)
    except JSONDecodeError:
        pass
    
    # 尝试修复不完整的JSON
    fixed_text = fix_incomplete_json(cleaned_text)
    if fixed_text:
        try:
            return json.loads(fixed_text)
        except JSONDecodeError:
            pass
    
    # 尝试查找JSON对象
    json_pattern = r'\{.*\}'
    match = re.search(json_pattern, cleaned_text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except JSONDecodeError:
            pass
    
    # 尝试查找JSON数组
    array_pattern = r'\[.*\]'
    match = re.search(array_pattern, cleaned_text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except JSONDecodeError:
            pass
    
    # 如果所有方法都失败，返回错误信息
    print(f"无法解析JSON响应: {cleaned_text[:200]}...")
    return {"error": "JSON解析失败", "raw_text": cleaned_text}


def fix_incomplete_json(text: str) -> str:
    """
    修复不完整的JSON响应

    Args:
        text: 原始文本

    Returns:
        修复后的JSON文本，如果无法修复则返回空字符串
    """
    # 首先尝试修复JSON字符串值中的未转义换行符和引号
    # 这是一个常见问题：LLM生成的JSON中，长字符串值可能包含未转义的换行符
    try:
        text = fix_json_string_values(text)
    except Exception:
        pass  # 如果修复失败，继续尝试其他方法

    # 移除多余的逗号和空白
    text = re.sub(r',\s*}', '}', text)
    text = re.sub(r',\s*]', ']', text)

    # 检查是否已经是有效的JSON
    try:
        json.loads(text)
        return text
    except JSONDecodeError:
        pass
    
    # 检查是否缺少开头的数组符号
    if text.strip().startswith('{') and not text.strip().startswith('['):
        # 如果以对象开始，尝试包装成数组
        if text.count('{') > 1:
            # 多个对象，包装成数组
            text = '[' + text + ']'
        else:
            # 单个对象，包装成数组
            text = '[' + text + ']'
    
    # 检查是否缺少结尾的数组符号
    if text.strip().endswith('}') and not text.strip().endswith(']'):
        # 如果以对象结束，尝试包装成数组
        if text.count('}') > 1:
            # 多个对象，包装成数组
            text = '[' + text + ']'
        else:
            # 单个对象，包装成数组
            text = '[' + text + ']'
    
    # 检查括号是否匹配
    open_braces = text.count('{')
    close_braces = text.count('}')
    open_brackets = text.count('[')
    close_brackets = text.count(']')
    
    # 修复不匹配的括号
    if open_braces > close_braces:
        text += '}' * (open_braces - close_braces)
    if open_brackets > close_brackets:
        text += ']' * (open_brackets - close_brackets)
    
    # 验证修复后的JSON是否有效
    try:
        json.loads(text)
        return text
    except JSONDecodeError:
        # 如果仍然无效，尝试更激进的修复
        return fix_aggressive_json(text)


def fix_aggressive_json(text: str) -> str:
    """
    更激进的JSON修复方法
    
    Args:
        text: 原始文本
        
    Returns:
        修复后的JSON文本
    """
    # 查找所有可能的JSON对象
    objects = re.findall(r'\{[^{}]*\}', text)
    
    if len(objects) >= 2:
        # 如果有多个对象，包装成数组
        return '[' + ','.join(objects) + ']'
    elif len(objects) == 1:
        # 如果只有一个对象，包装成数组
        return '[' + objects[0] + ']'
    else:
        # 如果没有找到对象，返回空数组
        return '[]'


def update_state_with_search_results(search_results: List[Dict[str, Any]], 
                                   paragraph_index: int, state: Any) -> Any:
    """
    将搜索结果更新到状态中
    
    Args:
        search_results: 搜索结果列表
        paragraph_index: 段落索引
        state: 状态对象
        
    Returns:
        更新后的状态对象
    """
    if 0 <= paragraph_index < len(state.paragraphs):
        # 获取最后一次搜索的查询（使用当前查询）
        current_query = ""
        if search_results:
            # 从搜索结果推断查询（这里需要改进以获取实际查询）
            current_query = "搜索查询"
        
        # 添加搜索结果到状态
        state.paragraphs[paragraph_index].research.add_search_results(
            current_query, search_results
        )
    
    return state


def validate_json_schema(data: Dict[str, Any], required_fields: List[str]) -> bool:
    """
    验证JSON数据是否包含必需字段
    
    Args:
        data: 要验证的数据
        required_fields: 必需字段列表
        
    Returns:
        验证是否通过
    """
    return all(field in data for field in required_fields)


def fix_json_string_values(text: str) -> str:
    """
    修复JSON字符串值中的未转义换行符和引号

    处理LLM生成的JSON中常见的格式问题：
    - 字符串值中包含未转义的换行符（\n）
    - 字符串值中包含未转义的引号

    Args:
        text: 原始JSON文本

    Returns:
        修复后的JSON文本
    """
    # 查找所有可能的键值对
    # 模式： "key": "value"
    # 我们需要修复value部分中的未转义字符

    def fix_value(match):
        """修复单个值中的未转义字符"""
        key = match.group(1)
        value = match.group(2)
        # 保留原有的引号格式
        quote = match.group(3)

        # 转义换行符
        value = value.replace('\\', '\\\\')  # 先转义已有的反斜杠
        value = value.replace('\n', '\\n')   # 转义换行符
        value = value.replace('\r', '\\r')   # 转义回车符
        value = value.replace('\t', '\\t')   # 转义制表符

        # 转义未转义的引号（但不要转义已转义的）
        # 这个比较复杂，因为我们需要避免双重转义
        # 简单的方法：统计引号数量，如果是奇数，可能有问题
        if value.count('"') > 0:
            # 尝试智能转义：只在需要的地方转义
            # 对于已经是正确JSON的，不要修改
            pass

        return f'"{key}": {quote}{value}{quote}'

    # 首先尝试简单的方法：修复明显的换行符问题
    # 查找形如 "key": "value 的模式，其中value包含换行符
    lines = text.split('\n')
    if len(lines) <= 1:
        return text  # 没有换行符，直接返回

    # 检查是否是JSON格式问题
    # 如果第一行以 { 开头且第二行不是完整的键值对，可能有问题
    if lines[0].strip().startswith('{'):
        # 尝试构建完整的JSON
        result = []
        in_string = False
        escape_next = False

        for i, char in enumerate(text):
            if escape_next:
                escape_next = False
                result.append(char)
                continue

            if char == '\\':
                escape_next = True
                result.append(char)
                continue

            if char == '"' and not escape_next:
                in_string = not in_string
                result.append(char)
                continue

            # 如果在字符串内遇到换行符，转义它
            if char == '\n' and in_string:
                result.append('\\n')
                continue

            if char == '\r' and in_string:
                result.append('\\r')
                continue

            if char == '\t' and in_string:
                result.append('\\t')
                continue

            result.append(char)

        return ''.join(result)

    return text


def truncate_content(content: str, max_length: int = 20000) -> str:
    """
    截断内容到指定长度

    Args:
        content: 原始内容
        max_length: 最大长度

    Returns:
        截断后的内容
    """
    if len(content) <= max_length:
        return content

    # 尝试在单词边界截断
    truncated = content[:max_length]
    last_space = truncated.rfind(' ')

    if last_space > max_length * 0.8:  # 如果最后一个空格位置合理
        return truncated[:last_space] + "..."
    else:
        return truncated + "..."


def format_search_results_for_prompt(search_results: List[Dict[str, Any]],
                                   max_length: int = 50000) -> List[str]:
    """
    格式化搜索结果用于提示词

    Args:
        search_results: 搜索结果列表（QueryResult.to_dict_for_llm()返回的字典）
        max_length: 每个结果的最大长度

    Returns:
        格式化后的内容列表
    """
    formatted_results = []

    for result in search_results:
        # 构建详细的内容，包含所有关键信息
        parts = []

        # 基本信息
        description = result.get('title', result.get('description', ''))
        if description:
            parts.append(f"## {description}")

        # 收益和风险
        expected_return = result.get('expected_return', '')
        risk_level = result.get('risk_level', '')
        if expected_return:
            parts.append(f"**预期收益**: {expected_return}")
        if risk_level:
            parts.append(f"**风险等级**: {risk_level}")

        # 涉及的市场
        markets = result.get('markets', [])
        if markets:
            parts.append(f"**涉及市场**: {', '.join(markets)}")

        # 涉及的事件
        events = result.get('events', [])
        if events:
            parts.append(f"**涉及事件**: {', '.join(events)}")

        # 计算详情
        calculation = result.get('calculation', {})
        if calculation:
            parts.append(f"**计算详情**:")
            for key, value in calculation.items():
                if isinstance(value, dict):
                    # 格式化嵌套字典
                    parts.append(f"  - {key}:")
                    for k, v in value.items():
                        parts.append(f"    - {k}: {v}")
                else:
                    parts.append(f"  - {key}: {value}")

        # 时间窗口
        time_window = result.get('time_window', '')
        if time_window:
            parts.append(f"**时间窗口**: {time_window}")

        # === 关键：包含details中的原始Market数据 ===
        details = result.get('details', {})
        if details:
            parts.append(f"**原始市场数据**:")

            # 遍历details中的每个条目（如market1, market2等）
            for detail_key, detail_value in details.items():
                if isinstance(detail_value, dict) and detail_value:
                    # 格式化每个market/event的数据
                    parts.append(f"\n### {detail_key}")

                    # 提取关键字段
                    if 'question' in detail_value:
                        parts.append(f"- 问题: {detail_value['question']}")
                    if 'condition_id' in detail_value:
                        parts.append(f"- Market ID: {detail_value['condition_id']}")
                    if 'event_id' in detail_value:
                        parts.append(f"- Event ID: {detail_value['event_id']}")
                    if 'yes_price' in detail_value:
                        parts.append(f"- Yes价格: {detail_value['yes_price']}")
                    if 'no_price' in detail_value:
                        parts.append(f"- No价格: {detail_value['no_price']}")

                    # 价格总和检查
                    if 'yes_price' in detail_value and 'no_price' in detail_value:
                        total = detail_value['yes_price'] + detail_value['no_price']
                        parts.append(f"- 价格总和: {total:.4f} {'(偏差!)' if abs(total - 1.0) > 0.01 else '(正常)'}")

                    # 流动性数据
                    if 'volume_24h' in detail_value:
                        parts.append(f"- 24h交易量: ${detail_value['volume_24h']:,.2f}")
                    if 'liquidity' in detail_value:
                        parts.append(f"- 市值: ${detail_value['liquidity']:,.2f}")
                    if 'spread' in detail_value:
                        parts.append(f"- 买卖价差: {detail_value['spread']:.4f}")

                    # 时间数据
                    if 'end_date' in detail_value:
                        parts.append(f"- 结束时间: {detail_value['end_date']}")

        # content字段（如果有）
        content = result.get('content', '')
        if content and content != description:
            parts.append(f"\n**详细说明**:\n{content}")

        # 合并所有部分
        full_content = "\n".join(parts)

        if full_content:
            # 截断过长的内容
            truncated_content = truncate_content(full_content, max_length)
            formatted_results.append(truncated_content)

    return formatted_results
