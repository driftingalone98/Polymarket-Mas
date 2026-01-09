import { Server as HttpServer } from 'http';
import { Server as SocketIOServer, Socket } from 'socket.io';
import { createAgentLog, parseLogLevel } from './agent-log.service';

/**
 * Socket.IO 服务 - 用于实时消息推送
 */
class SocketService {
  private io: SocketIOServer | null = null;
  private connectedClients: Set<Socket> = new Set();

  /**
   * 初始化 Socket.IO 服务器
   */
  initialize(server: HttpServer) {
    this.io = new SocketIOServer(server, {
      cors: {
        origin: '*', // 生产环境应该限制来源
        methods: ['GET', 'POST'],
      },
    });

    this.io.on('connection', (socket: Socket) => {
      console.log(`客户端连接: ${socket.id}`);
      this.connectedClients.add(socket);

      socket.on('disconnect', () => {
        console.log(`客户端断开: ${socket.id}`);
        this.connectedClients.delete(socket);
      });

      // 客户端请求状态
      socket.on('request_status', () => {
        // 可以在这里发送当前状态
        socket.emit('status_update', { message: '已连接' });
      });
    });

    console.log('Socket.IO 服务已启动');
  }

  /**
   * 发送控制台输出消息
   */
  emitConsoleOutput(
    app: string,
    line: string,
    runId?: number,
    agentRunId?: number
  ) {
    if (this.io) {
      const timestamp = new Date().toLocaleTimeString('zh-CN', {
        hour12: false,
      });
      const formattedLine = `[${timestamp}] ${line}`;
      
      this.io.emit('console_output', {
        app,
        line: formattedLine,
        runId,
        agentRunId,
      });

      // 如果有 agentRunId，自动保存日志到数据库
      if (agentRunId) {
        // 异步保存日志，不阻塞主流程
        createAgentLog({
          agentRunId,
          logLevel: parseLogLevel(line),
          message: line,
        }).catch((error) => {
          // 静默处理错误，避免影响主流程
          // 可能是表还未创建，这是正常的
          if (error?.code !== 'P2001' && error?.code !== 'P2025') {
            console.error('保存 Agent 运行日志失败:', error);
          }
        });
      }
    }
  }

  /**
   * 发送论坛消息（来自 Agent 的发言）
   */
  emitForumMessage(data: {
    source: string; // 'FRED' | 'NTY' | 'QUERY' | 'HOST'
    content: string;
    timestamp?: string;
    runId?: number;
    agentRunId?: number;
  }) {
    if (this.io) {
      const timestamp = data.timestamp || new Date().toLocaleTimeString('zh-CN', {
        hour12: false,
      });
      
      this.io.emit('forum_message', {
        type: data.source === 'HOST' ? 'host' : 'agent',
        source: this.getDisplayName(data.source),
        content: data.content,
        timestamp,
        runId: data.runId,
        agentRunId: data.agentRunId,
      });
    }
  }

  /**
   * 发送状态更新
   */
  emitStatusUpdate(data: {
    runId?: number;
    agentRunId?: number;
    source?: string;
    status: 'running' | 'completed' | 'failed' | 'pending';
    message?: string;
  }) {
    if (this.io) {
      this.io.emit('status_update', data);
    }
  }

  /**
   * 发送新闻消息（从 Agent 输出中提取的新闻）
   */
  emitNewsMessage(data: {
    source: string; // 'fred' | 'nty' | 'query' | 'opportunity'
    news: string;
    count?: number;
    runId?: number;
    agentRunId?: number;
  }) {
    if (this.io) {
      this.io.emit('news_message', {
        source: data.source.toUpperCase(),
        displayName: this.getDisplayName(data.source.toUpperCase()),
        news: data.news,
        count: data.count || 1,
        timestamp: new Date().toLocaleTimeString('zh-CN', { hour12: false }),
        runId: data.runId,
        agentRunId: data.agentRunId,
      });
    }
  }

  /**
   * 获取显示名称
   */
  private getDisplayName(source: string): string {
    const displayNames: Record<string, string> = {
      FRED: 'Fred Engine',
      NTY: 'Nty Engine',
      QUERY: 'Query Engine',
      HOST: 'Forum Host',
    };
    return displayNames[source] || source;
  }

  /**
   * 获取连接的客户端数量
   */
  getConnectedClientsCount(): number {
    return this.connectedClients.size;
  }
}

export const socketService = new SocketService();

