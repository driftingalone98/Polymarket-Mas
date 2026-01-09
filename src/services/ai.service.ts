/**
 * AI 服务
 * 用于优化预测问题，基于原始问题和可选结果生成更好的查询
 */

interface OptimizeQueryOptions {
  originalQuery: string;
  possibleResults: string[];
}

interface OptimizeQueryResult {
  optimizedQuery: string;
  reasoning?: string;
}

/**
 * 优化预测查询
 * 根据原始问题和可选结果，使用 AI 生成更优化的查询语句
 */
export const optimizePredictionQuery = async (
  options: OptimizeQueryOptions
): Promise<OptimizeQueryResult> => {
  const { originalQuery, possibleResults } = options;

  // 如果没有配置 AI API，直接返回原始查询
  const apiKey = process.env.AI_API_KEY;
  const apiBaseUrl = process.env.AI_API_BASE_URL;
  const modelName = process.env.AI_MODEL_NAME || 'gpt-3.5-turbo';

  if (!apiKey) {
    console.warn('AI_API_KEY 未配置，跳过查询优化，使用原始查询');
    return {
      optimizedQuery: originalQuery,
      reasoning: 'AI 服务未配置，使用原始查询',
    };
  }

  try {
    // 构建优化提示词
    const systemPrompt = `你是一个专业的查询优化助手。你的任务是根据原始问题和可选结果，生成一个更清晰、更具体、更适合用于预测语句。

要求：
1. 使预测语句更加具体
2. 考虑可选结果，确保查询能够帮助区分这些结果,
3. 使用简洁、专业的语言
4. 明确预测需要回答的内容

只返回优化后的查询语句，不要包含其他解释。`;

    const userPrompt = `原始问题：${originalQuery}

可选结果：${possibleResults.join('、')}

请优化这个查询语句，使其更适合用于数据搜索和预测分析。`;

    // 调用 OpenAI API
    const response = await fetch(apiBaseUrl || 'https://api.openai.com/v1/chat/completions', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${apiKey}`,
      },
      body: JSON.stringify({
        model: modelName,
        messages: [
          { role: 'system', content: systemPrompt },
          { role: 'user', content: userPrompt },
        ],
        temperature: 0.7,
        max_tokens: 200,
      }),
    });

    if (!response.ok) {
      const errorText = await response.text();
      console.error('AI API 调用失败:', response.status, errorText);
      throw new Error(`AI API 调用失败: ${response.status}`);
    }

    const data = await response.json() as any;
    const optimizedQuery = data.choices?.[0]?.message?.content?.trim() || originalQuery;

    console.log(`查询优化完成: "${originalQuery}" -> "${optimizedQuery}"`);

    return {
      optimizedQuery,
      reasoning: '使用 AI 服务优化查询',
    };
  } catch (error) {
    console.error('优化查询时出错:', error);
    // 出错时返回原始查询，不中断流程
    return {
      optimizedQuery: originalQuery,
      reasoning: `优化失败，使用原始查询: ${error instanceof Error ? error.message : '未知错误'}`,
    };
  }
};

/**
 * 批量优化查询（如果需要）
 */
export const optimizePredictionQueries = async (
  queries: OptimizeQueryOptions[]
): Promise<OptimizeQueryResult[]> => {
  // 可以并行优化，但要注意 API 限制
  const results = await Promise.all(
    queries.map((query) => optimizePredictionQuery(query))
  );
  return results;
};

interface SelectOptionOptions {
  originalQuery: string;
  possibleResults: string[];
  mergedReport: string;
}

interface SelectOptionResult {
  selectedOption: string; // 选择的选项
  confidence: number; // 置信度 (0-1)
  reasoning?: string; // 选择理由
}

/**
 * 根据合并后的报告选择预测选项
 * 使用 AI 分析报告内容，选择最合适的选项并给出置信度
 */
export const selectPredictionOption = async (
  options: SelectOptionOptions
): Promise<SelectOptionResult> => {
  const { originalQuery, possibleResults, mergedReport } = options;

  // 如果没有配置 AI API，返回默认值
  const apiKey = process.env.AI_API_KEY;
  const apiBaseUrl = process.env.AI_API_BASE_URL;
  const modelName = process.env.AI_MODEL_NAME || 'gpt-3.5-turbo';

  if (!apiKey) {
    console.warn('AI_API_KEY 未配置，跳过选项选择，使用默认值');
    return {
      selectedOption: possibleResults[0] || '是',
      confidence: 0.5,
      reasoning: 'AI 服务未配置，使用默认选项',
    };
  }

  try {
    // 构建选择提示词
    const systemPrompt = `你是一个专业的预测分析助手。你的任务是根据合并后的预测报告，选择最合适的选项并给出置信度。

要求：
1. 仔细分析报告中的所有信息
2. 根据证据的强度和数量选择最合适的选项
3. 给出一个 0-1 之间的置信度（0.5 表示不确定，接近 1 表示非常确定）
4. 提供简洁的选择理由

请以 JSON 格式返回结果：
{
  "selectedOption": "选择的选项",
  "confidence": 0.75,
  "reasoning": "选择理由"
}`;

    const userPrompt = `原始问题：${originalQuery}

可选结果：${possibleResults.join('、')}

合并后的预测报告：
${mergedReport}

请分析报告内容，选择最合适的选项，并给出置信度。`;

    // 调用 OpenAI API
    const response = await fetch(apiBaseUrl || 'https://api.openai.com/v1/chat/completions', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'Authorization': `Bearer ${apiKey}`,
      },
      body: JSON.stringify({
        model: modelName,
        messages: [
          { role: 'system', content: systemPrompt },
          { role: 'user', content: userPrompt },
        ],
        temperature: 0.3, // 降低温度以获得更确定的结果
        max_tokens: 500,
        response_format: { type: 'json_object' }, // 要求返回 JSON 格式
      }),
    });

    if (!response.ok) {
      const errorText = await response.text();
      console.error('AI API 调用失败:', response.status, errorText);
      throw new Error(`AI API 调用失败: ${response.status}`);
    }

    const data = await response.json() as any;
    let content = data.choices?.[0]?.message?.content?.trim() || '{}';

    // 如果内容被包裹在代码块中，提取 JSON 部分
    // 处理 ```json ... ``` 或 ``` ... ``` 格式
    const jsonBlockMatch = content.match(/```(?:json)?\s*([\s\S]*?)\s*```/);
    if (jsonBlockMatch) {
      content = jsonBlockMatch[1].trim();
    }

    // 解析 JSON 响应
    let result: SelectOptionResult;
    try {
      const parsed = JSON.parse(content);
      console.log('parsed', parsed)
      // 验证选择的选项是否在可选结果中
      const selectedOption = parsed.selectedOption || possibleResults[0] || '是';
      if (!possibleResults.includes(selectedOption)) {
        console.warn(`AI 选择的选项 "${selectedOption}" 不在可选结果中，使用第一个选项`);
        result = {
          selectedOption: possibleResults[0] || '是',
          confidence: Math.max(0, Math.min(1, parsed.confidence || 0.5)),
          reasoning: parsed.reasoning || '选项不在可选结果中，使用默认选项',
        };
      } else {
        result = {
          selectedOption,
          confidence: Math.max(0, Math.min(1, parsed.confidence || 0.5)), // 确保在 0-1 范围内
          reasoning: parsed.reasoning,
        };
      }
    } catch (parseError) {
      console.error('解析 AI 响应失败:', parseError);
      // 如果解析失败，尝试从文本中提取
      result = {
        selectedOption: possibleResults[0] || '是',
        confidence: 0.5,
        reasoning: 'AI 响应解析失败，使用默认选项',
      };
    }

    console.log(`选项选择完成: 选择 "${result.selectedOption}"，置信度: ${(result.confidence * 100).toFixed(1)}%`);

    return result;
  } catch (error) {
    console.error('选择选项时出错:', error);
    // 出错时返回默认值，不中断流程
    return {
      selectedOption: possibleResults[0] || '是',
      confidence: 0.5,
      reasoning: `选择失败，使用默认选项: ${error instanceof Error ? error.message : '未知错误'}`,
    };
  }
};

