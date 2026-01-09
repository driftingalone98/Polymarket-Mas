"""
关键词优化中间件
使用Qwen AI将Agent生成的搜索词优化为更适合Polymarket机会检测查询的关键词
"""

from openai import OpenAI
import json
import sys
import os
from typing import List, Dict, Any
from dataclasses import dataclass

# 添加项目根目录到Python路径以导入config
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
from config import settings

# 添加utils目录到Python路径
current_dir = os.path.dirname(os.path.abspath(__file__))
root_dir = os.path.dirname(os.path.dirname(current_dir))
utils_dir = os.path.join(root_dir, 'utils')
if utils_dir not in sys.path:
    sys.path.append(utils_dir)

from retry_helper import with_graceful_retry, SEARCH_API_RETRY_CONFIG

@dataclass
class KeywordOptimizationResponse:
    """关键词优化响应"""
    original_query: str
    optimized_keywords: List[str]
    reasoning: str
    success: bool
    error_message: str = ""

class KeywordOptimizer:
    """
    关键词优化器
    使用硅基流动的Qwen3模型将Agent生成的搜索词优化为更贴近市场套利分析的关键词
    """
    
    def __init__(self, api_key: str = None, base_url: str = None, model_name: str = None):
        """
        初始化关键词优化器
        
        Args:
            api_key: 硅基流动API密钥，如果不提供则从配置文件读取
            base_url: 接口基础地址，默认使用配置文件提供的SiliconFlow地址
        """
        self.api_key = api_key or settings.KEYWORD_OPTIMIZER_API_KEY

        if not self.api_key:
            raise ValueError("未找到硅基流动API密钥，请在config.py中设置KEYWORD_OPTIMIZER_API_KEY")

        self.base_url = base_url or settings.KEYWORD_OPTIMIZER_BASE_URL

        self.client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url
        )
        self.model = model_name or settings.KEYWORD_OPTIMIZER_MODEL_NAME
    
    def optimize_keywords(self, original_query: str, context: str = "") -> KeywordOptimizationResponse:
        """
        优化搜索关键词
        
        Args:
            original_query: Agent生成的原始搜索查询
            context: 额外的上下文信息（如段落标题、内容描述等）
            
        Returns:
            KeywordOptimizationResponse: 优化后的关键词列表
        """
        print(f"🔍 关键词优化中间件: 处理查询 '{original_query}'")
        
        try:
            # 构建优化prompt
            system_prompt = self._build_system_prompt()
            user_prompt = self._build_user_prompt(original_query, context)
            
            # 调用Qwen API
            response = self._call_qwen_api(system_prompt, user_prompt)
            
            if response["success"]:
                # 解析响应
                content = response["content"]
                try:
                    # 尝试解析JSON格式的响应
                    if content.strip().startswith('{'):
                        parsed = json.loads(content)
                        keywords = parsed.get("keywords", [])
                        reasoning = parsed.get("reasoning", "")
                    elif content.strip().startswith('['):
                        # 直接是数组格式
                        keywords = json.loads(content)
                        reasoning = "直接返回关键词数组"
                    else:
                        # 如果不是JSON格式，尝试从文本中提取关键词
                        keywords = self._extract_keywords_from_text(content)
                        reasoning = content

                    # 调试：显示API返回的原始关键词
                    print(f"  📥 API返回原始关键词: {keywords}")

                    # 处理特殊情况：如果keywords是字符串列表，其中包含JSON数组字符串
                    cleaned_keywords = []
                    for kw in keywords:
                        if isinstance(kw, str):
                            # 检查是否是JSON数组字符串（如'["NBA", "basketball"]'）
                            if kw.startswith('[') and kw.endswith(']'):
                                try:
                                    parsed_array = json.loads(kw)
                                    if isinstance(parsed_array, list):
                                        cleaned_keywords.extend(parsed_array)
                                    else:
                                        cleaned_keywords.append(kw)
                                except:
                                    cleaned_keywords.append(kw)
                            else:
                                cleaned_keywords.append(kw)
                        else:
                            cleaned_keywords.append(str(kw))

                    keywords = cleaned_keywords

                    # 验证关键词质量
                    validated_keywords = self._validate_keywords(keywords)

                    print(f"✅ 优化成功: {len(validated_keywords)}个关键词")
                    for i, keyword in enumerate(validated_keywords, 1):
                        print(f"   {i}. '{keyword}'")
                    
                    return KeywordOptimizationResponse(
                        original_query=original_query,
                        optimized_keywords=validated_keywords,
                        reasoning=reasoning,
                        success=True
                    )
                
                except Exception as e:
                    print(f"⚠️ 解析响应失败，使用备用方案: {str(e)}")
                    # 备用方案：从原始查询中提取关键词
                    fallback_keywords = self._fallback_keyword_extraction(original_query)
                    return KeywordOptimizationResponse(
                        original_query=original_query,
                        optimized_keywords=fallback_keywords,
                        reasoning="API响应解析失败，使用备用关键词提取",
                        success=True
                    )
            else:
                print(f"❌ API调用失败: {response['error']}")
                # 使用备用方案
                fallback_keywords = self._fallback_keyword_extraction(original_query)
                return KeywordOptimizationResponse(
                    original_query=original_query,
                    optimized_keywords=fallback_keywords,
                    reasoning="API调用失败，使用备用关键词提取",
                    success=True,
                    error_message=response['error']
                )
                
        except Exception as e:
            print(f"❌ 关键词优化失败: {str(e)}")
            # 最终备用方案
            fallback_keywords = self._fallback_keyword_extraction(original_query)
            return KeywordOptimizationResponse(
                original_query=original_query,
                optimized_keywords=fallback_keywords,
                reasoning="系统错误，使用备用关键词提取",
                success=False,
                error_message=str(e)
            )
    
    def _build_system_prompt(self) -> str:
        """构建系统prompt"""
        return """你是一位专业的Polymarket搜索关键词优化专家。你的任务是将用户提供的搜索查询优化为更适合在Polymarket市场数据库中查找相关市场的关键词。

**核心原则**：
1. **保留原始查询**：首先保留用户的原始查询，不要删除
2. **添加高相关性词汇**：只添加与查询高度相关的词汇
3. **避免过度泛化**：不要添加太通用的词（如单独的"championship"或"award"会匹配到很多无关运动）
4. **使用具体限定词**：对于通用术语，添加具体的限定（如用"NBA championship"而非单独的"championship"）
5. **简洁有效**：每个关键词应该是独立的搜索词，尽量不含空格（除非是专有名词）

**输出格式**：
请以JSON格式返回结果：
{
    "keywords": ["关键词1", "关键词2", "关键词3"],
    "reasoning": "选择这些关键词的理由"
}

**关键词选择策略**：
- 对于专有名词（如NBA、Tesla、Trump），保留原始查询并添加相关变体
- 对于通用术语（championship、award），必须添加限定词（如"{原查询} championship"而不是单独的"championship"）
- 优先使用具体的词汇而非通用词汇
- 确保关键词与原始查询的语义高度相关
- 添加的词汇应该是Polymarket上实际使用的术语

**通用示例（适用于任何主题）**：

输入："NBA"
输出：
{
    "keywords": ["NBA", "NBA championship", "NBA MVP", "playoffs", "basketball"],
    "reasoning": "保留原始查询'NBA'，添加带限定的相关术语（NBA championship而非单独的championship）、NBA MVP、playoffs（季后赛）、basketball（运动类型）"
}

输入："Tesla"
输出：
{
    "keywords": ["Tesla", "Tesla stock", "TSLA", "Elon Musk", "EV"],
    "reasoning": "保留原始查询'Tesla'，添加相关词汇'Tesla stock'（而非单独的stock）、股票代码'TSLA'、CEO'Elon Musk'、行业'EV'"
}

输入："election"
输出：
{
    "keywords": ["election", "presidential election", "vote", "president", "campaign"],
    "reasoning": "保留原始查询'election'，添加具体类型'presidential election'、动作'vote'、相关角色'president'、活动'campaign'"
}

**最重要的规则**：
- 如果原始查询是专有名词（如NBA、Tesla），必须保留它
- 如果要添加通用词（championship、award、trade），必须在前面加上原始查询作为限定
- 添加的关键词数量控制在3-5个
- 确保所有关键词都与原始查询高度相关

"""

    def _build_user_prompt(self, original_query: str, context: str) -> str:
        """构建用户prompt"""
        prompt = f"请将以下搜索查询优化为适合Polymarket市场数据库查询的关键词：\n\n原始查询：{original_query}"

        if context:
            prompt += f"\n\n上下文信息：{context}"

        prompt += "\n\n请记住："
        prompt += "\n1. 必须保留原始查询作为第一个关键词"
        prompt += "\n2. 添加的相关词汇必须与原始查询高度相关"
        prompt += "\n3. 避免使用单独的通用词（如championship、award），应使用{原查询} championship格式"
        prompt += "\n4. 确保返回的是标准JSON格式，不要有额外的思考或说明"

        return prompt
    
    @with_graceful_retry(SEARCH_API_RETRY_CONFIG, default_return={"success": False, "error": "关键词优化服务暂时不可用"})
    def _call_qwen_api(self, system_prompt: str, user_prompt: str) -> Dict[str, Any]:
        """调用Qwen API"""
        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.7,
            )

            if response.choices:
                content = response.choices[0].message.content
                return {"success": True, "content": content}
            else:
                return {"success": False, "error": "API返回格式异常"}
        except Exception as e:
            return {"success": False, "error": f"API调用异常: {str(e)}"}
    
    def _extract_keywords_from_text(self, text: str) -> List[str]:
        """从文本中提取关键词（当JSON解析失败时使用）"""
        # 简单的关键词提取逻辑
        lines = text.split('\n')
        keywords = []
        
        for line in lines:
            line = line.strip()
            # 查找可能的关键词
            if '：' in line or ':' in line:
                parts = line.split('：') if '：' in line else line.split(':')
                if len(parts) > 1:
                    potential_keywords = parts[1].strip()
                    # 尝试分割关键词
                    if '、' in potential_keywords:
                        keywords.extend([k.strip() for k in potential_keywords.split('、')])
                    elif ',' in potential_keywords:
                        keywords.extend([k.strip() for k in potential_keywords.split(',')])
                    else:
                        keywords.append(potential_keywords)
        
        # 如果没有找到，尝试其他方法
        if not keywords:
            # 查找引号中的内容
            import re
            quoted_content = re.findall(r'["""\'](.*?)["""\']', text)
            keywords.extend(quoted_content)
        
        # 清理和验证关键词
        cleaned_keywords = []
        for keyword in keywords[:20]:  # 最多20个
            keyword = keyword.strip().strip('"\'""''')
            if keyword and len(keyword) <= 20:  # 合理长度
                cleaned_keywords.append(keyword)
        
        return cleaned_keywords[:20]
    
    def _validate_keywords(self, keywords: List[str]) -> List[str]:
        """验证和清理关键词"""
        validated = []

        # 不良关键词（过于专业或官方）
        bad_keywords = {
            '态度分析', '公众反应', '情绪倾向',
            '未来展望', '发展趋势', '战略规划', '政策导向', '管理机制'
        }

        for keyword in keywords:
            if isinstance(keyword, str):
                keyword = keyword.strip().strip('"\'""\'')

                # 基本验证
                if (keyword and
                    len(keyword) <= 20 and
                    len(keyword) >= 1 and
                    not any(bad_word in keyword for bad_word in bad_keywords)):
                    validated.append(keyword)

        return validated[:20]  # 最多返回20个关键词
    
    def _fallback_keyword_extraction(self, original_query: str) -> List[str]:
        """备用关键词提取方案"""
        # 简单的关键词提取逻辑
        # 移除常见的无用词汇
        stop_words = {'、'}
        
        # 分割查询
        import re
        # 按空格、标点分割
        tokens = re.split(r'[\s，。！？；：、]+', original_query)
        
        keywords = []
        for token in tokens:
            token = token.strip()
            if token and token not in stop_words and len(token) >= 2:
                keywords.append(token)
        
        # 如果没有有效关键词，使用原始查询的第一个词
        if not keywords:
            first_word = original_query.split()[0] if original_query.split() else original_query
            keywords = [first_word] if first_word else ["热门"]
        
        return keywords[:20]

# 全局实例
keyword_optimizer = KeywordOptimizer()
