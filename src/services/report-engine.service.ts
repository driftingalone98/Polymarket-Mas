import axios, { AxiosInstance } from 'axios';

/**
 * ReportEngine 服务
 * 调用 poly-mas 的 ReportEngine 生成综合报告
 */
class ReportEngineService {
  private client: AxiosInstance;
  private baseUrl: string;

  constructor() {
    // poly-mas Flask 服务的地址
    this.baseUrl = process.env.REPORT_ENGINE_API_URL || 'http://localhost:5000';
    this.client = axios.create({
      baseURL: `${this.baseUrl}/api/report`,
      timeout: 300000, // 5分钟超时（报告生成可能需要较长时间）
      headers: {
        'Content-Type': 'application/json',
      },
    });
  }

  /**
   * 检查 ReportEngine 状态
   */
  async checkStatus(): Promise<{
    success: boolean;
    initialized?: boolean;
    engines_ready?: boolean;
    error?: string;
  }> {
    try {
      const response = await this.client.get('/status');
      return response.data;
    } catch (error: any) {
      console.error('检查 ReportEngine 状态失败:', error.message);
      return {
        success: false,
        error: error.message || 'ReportEngine 服务不可用',
      };
    }
  }

  /**
   * 生成综合报告
   * @param query 查询内容
   * @param reports 三个子agent的报告（按顺序：query, fred, nty）
   * @param customTemplate 自定义模板（可选）
   * @returns 生成的HTML报告内容
   */
  async generateReport(
    query: string,
    reports: string[],
    customTemplate?: string
  ): Promise<{
    success: boolean;
    htmlContent?: string;
    taskId?: string;
    error?: string;
  }> {
    try {
      // 由于 ReportEngine 需要从文件系统读取报告，我们需要先准备文件
      // 但为了简化，我们可以直接调用 ReportAgent 的方法
      // 或者通过 HTTP API，但需要先写入文件

      // 方案1：如果 poly-mas Flask 服务在运行，通过 API 调用
      // 但这需要先写入文件，比较复杂

      // 方案2：直接调用 Python 脚本，使用 ReportAgent
      // 这是更简单的方式

      // 暂时返回错误，提示需要实现
      return {
        success: false,
        error: 'ReportEngine 调用需要先准备报告文件',
      };
    } catch (error: any) {
      console.error('生成报告失败:', error.message);
      return {
        success: false,
        error: error.message || '报告生成失败',
      };
    }
  }

  /**
   * 通过 API 生成报告（需要先准备文件）
   * @param query 查询内容
   * @param customTemplate 自定义模板
   * @returns taskId
   */
  async generateReportViaAPI(
    query: string,
    customTemplate?: string
  ): Promise<{
    success: boolean;
    taskId?: string;
    error?: string;
  }> {
    try {
      const response = await this.client.post('/generate', {
        query,
        custom_template: customTemplate || '',
      });

      if (response.data.success) {
        return {
          success: true,
          taskId: response.data.task_id,
        };
      } else {
        return {
          success: false,
          error: response.data.error || '报告生成启动失败',
        };
      }
    } catch (error: any) {
      console.error('启动报告生成失败:', error.message);
      return {
        success: false,
        error: error.message || '启动报告生成失败',
      };
    }
  }

  /**
   * 获取报告生成进度
   * @param taskId 任务ID
   */
  async getProgress(taskId: string): Promise<{
    success: boolean;
    task?: {
      status: string;
      progress: number;
      error_message?: string;
    };
    error?: string;
  }> {
    try {
      const response = await this.client.get(`/progress/${taskId}`);
      return response.data;
    } catch (error: any) {
      console.error('获取报告进度失败:', error.message);
      return {
        success: false,
        error: error.message || '获取进度失败',
      };
    }
  }

  /**
   * 获取报告结果
   * @param taskId 任务ID
   */
  async getResult(taskId: string): Promise<{
    success: boolean;
    htmlContent?: string;
    error?: string;
  }> {
    try {
      const response = await this.client.get(`/result/${taskId}/json`);
      if (response.data.success) {
        return {
          success: true,
          htmlContent: response.data.html_content,
        };
      } else {
        return {
          success: false,
          error: response.data.error || '获取报告结果失败',
        };
      }
    } catch (error: any) {
      console.error('获取报告结果失败:', error.message);
      return {
        success: false,
        error: error.message || '获取报告结果失败',
      };
    }
  }
}

export const reportEngineService = new ReportEngineService();

