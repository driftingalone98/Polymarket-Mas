/**
 * 测试 selectPredictionOption 函数
 */

import * as dotenv from 'dotenv';
import { selectPredictionOption } from '../services/ai.service';

// 加载环境变量
dotenv.config();

async function testSelectPredictionOption() {
  console.log('开始测试 selectPredictionOption...\n');

  // 测试数据
  const testData = {
    originalQuery: '2025年黄金收盘价会是多少？（4000-5000美元）',
    possibleResults: ["4300-4400美元","4500-4600美元","4500-4600美元","4600-4700美元"],
    mergedReport: `<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>2025年黄金收盘价事态发展预测与影响预判报告（截至2025年12月25日）</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
    <style>
        :root {
            --primary-color: #2c3e50;
            --secondary-color: #3498db;
            --accent-color: #e74c3c;
            --success-color: #27ae60;
            --warning-color: #f39c12;
            --bg-color: #ffffff;
            --text-color: #2c3e50;
            --border-color: #ecf0f1;
            --shadow-color: rgba(0, 0, 0, 0.1);
        }

        [data-theme="dark"] {
            --primary-color: #ecf0f1;
            --secondary-color: #3498db;
            --accent-color: #e74c3c;
            --success-color: #27ae60;
            --warning-color: #f39c12;
            --bg-color: #1a1a1a;
            --text-color: #ecf0f1;
            --border-color: #2c3e50;
            --shadow-color: rgba(255, 255, 255, 0.1);
        }

        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }

        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
            background-color: var(--bg-color);
            color: var(--text-color);
            line-height: 1.6;
            transition: all 0.3s ease;
        }

        .container {
            max-width: 1400px;
            margin: 0 auto;
            padding: 20px;
        }

        header {
            background: linear-gradient(135deg, var(--primary-color) 0%, var(--secondary-color) 100%);
            color: white;
            padding: 40px 20px;
            margin: -20px -20px 40px -20px;
            box-shadow: 0 4px 6px var(--shadow-color);
        }

        h1 {
            font-size: 2.5rem;
            margin-bottom: 10px;
            font-weight: 700;
        }

        .subtitle {
            font-size: 1.2rem;
            opacity: 0.9;
        }

        .toc {
            background: var(--bg-color);
            border: 1px solid var(--border-color);
            border-radius: 10px;
            padding: 30px;
            margin-bottom: 40px;
            box-shadow: 0 2px 4px var(--shadow-color);
        }

        .toc h2 {
            color: var(--primary-color);
            margin-bottom: 20px;
            font-size: 1.5rem;
        }

        .toc ul {
            list-style: none;
            padding-left: 0;
        }

        .toc li {
            margin: 10px 0;
        }

        .toc a {
            color: var(--secondary-color);
            text-decoration: none;
            padding: 8px 12px;
            border-radius: 5px;
            transition: all 0.3s ease;
            display: block;
        }

        .toc a:hover {
            background: var(--secondary-color);
            color: white;
            transform: translateX(5px);
        }

        .section {
            background: var(--bg-color);
            border: 1px solid var(--border-color);
            border-radius: 10px;
            padding: 30px;
            margin-bottom: 30px;
            box-shadow: 0 2px 4px var(--shadow-color);
        }

        .section h2 {
            color: var(--primary-color);
            border-bottom: 3px solid var(--secondary-color);
            padding-bottom: 10px;
            margin-bottom: 25px;
            font-size: 1.8rem;
        }

        .section h3 {
            color: var(--primary-color);
            margin: 25px 0 15px 0;
            font-size: 1.4rem;
        }

        .section h4 {
            color: var(--secondary-color);
            margin: 20px 0 10px 0;
            font-size: 1.2rem;
        }

        table {
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
            background: var(--bg-color);
        }

        th, td {
            padding: 12px;
            text-align: left;
            border: 1px solid var(--border-color);
        }

        th {
            background: var(--primary-color);
            color: white;
            font-weight: 600;
        }

        tr:nth-child(even) {
            background: var(--bg-color);
            opacity: 0.8;
        }

        tr:hover {
            background: var(--secondary-color);
            color: white;
            transition: all 0.3s ease;
        }

        .highlight-box {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 20px;
            border-radius: 10px;
            margin: 20px 0;
            box-shadow: 0 4px 6px var(--shadow-color);
        }

        .warning-box {
            background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
            color: white;
            padding: 20px;
            border-radius: 10px;
            margin: 20px 0;
            box-shadow: 0 4px 6px var(--shadow-color);
        }

        .success-box {
            background: linear-gradient(135deg, #fa709a 0%, #fee140 100%);
            color: white;
            padding: 20px;
            border-radius: 10px;
            margin: 20px 0;
            box-shadow: 0 4px 6px var(--shadow-color);
        }

        .chart-container {
            position: relative;
            height: 400px;
            margin: 30px 0;
        }

        .grid-2 {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(45%, 1fr));
            gap: 20px;
            margin: 20px 0;
        }

        .grid-3 {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(30%, 1fr));
            gap: 20px;
            margin: 20px 0;
        }

        .card {
            background: var(--bg-color);
            border: 1px solid var(--border-color);
            border-radius: 10px;
            padding: 20px;
            box-shadow: 0 2px 4px var(--shadow-color);
            transition: transform 0.3s ease;
        }

        .card:hover {
            transform: translateY(-5px);
            box-shadow: 0 4px 8px var(--shadow-color);
        }

        .card h3 {
            color: var(--secondary-color);
            margin-bottom: 15px;
        }

        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin: 30px 0;
        }

        .stat-card {
            background: linear-gradient(135deg, var(--primary-color) 0%, var(--secondary-color) 100%);
            color: white;
            padding: 25px;
            border-radius: 10px;
            text-align: center;
            box-shadow: 0 4px 6px var(--shadow-color);
            transition: transform 0.3s ease;
        }

        .stat-card:hover {
            transform: scale(1.05);
        }

        .stat-number {
            font-size: 2.5rem;
            font-weight: bold;
            margin: 10px 0;
        }

        .stat-label {
            font-size: 0.9rem;
            opacity: 0.9;
        }

        .toolbar {
            position: fixed;
            top: 20px;
            right: 20px;
            z-index: 1000;
            display: flex;
            gap: 10px;
        }

        .toolbar button {
            background: var(--secondary-color);
            color: white;
            border: none;
            padding: 10px 15px;
            border-radius: 5px;
            cursor: pointer;
            transition: all 0.3s ease;
            font-size: 16px;
        }

        .toolbar button:hover {
            background: var(--primary-color);
            transform: scale(1.05);
        }

        .probability-bar {
            background: var(--border-color);
            height: 30px;
            border-radius: 15px;
            overflow: hidden;
            margin: 10px 0;
        }

        .probability-fill {
            height: 100%;
            background: linear-gradient(90deg, var(--success-color), var(--warning-color), var(--accent-color));
            transition: width 1s ease;
        }

        .tag {
            display: inline-block;
            background: var(--secondary-color);
            color: white;
            padding: 5px 10px;
            border-radius: 15px;
            margin: 5px;
            font-size: 0.85rem;
        }

        .timeline {
            position: relative;
            padding-left: 30px;
            margin: 30px 0;
        }

        .timeline::before {
            content: '';
            position: absolute;
            left: 10px;
            top: 0;
            bottom: 0;
            width: 2px;
            background: var(--secondary-color);
        }

        .timeline-item {
            position: relative;
            margin-bottom: 30px;
            padding: 15px;
            background: var(--bg-color);
            border: 1px solid var(--border-color);
            border-radius: 10px;
        }

        .timeline-item::before {
            content: '';
            position: absolute;
            left: -25px;
            top: 20px;
            width: 12px;
            height: 12px;
            border-radius: 50%;
            background: var(--secondary-color);
            border: 2px solid var(--bg-color);
        }

        @media (max-width: 768px) {
            .container {
                padding: 10px;
            }

            h1 {
                font-size: 1.8rem;
            }

            .grid-2, .grid-3 {
                grid-template-columns: 1fr;
            }

            .toolbar {
                top: 10px;
                right: 10px;
            }

            .toolbar button {
                padding: 8px 10px;
                font-size: 14px;
            }
        }

        .collapsible {
            background: var(--bg-color);
            color: var(--primary-color);
            cursor: pointer;
            padding: 18px;
            width: 100%;
            border: 1px solid var(--border-color);
            border-radius: 10px;
            text-align: left;
            outline: none;
            font-size: 1.1rem;
            transition: all 0.3s ease;
            margin: 10px 0;
        }

        .collapsible:hover {
            background: var(--secondary-color);
            color: white;
        }

        .collapsible.active {
            background: var(--secondary-color);
            color: white;
        }

        .collapsible-content {
            max-height: 0;
            overflow: hidden;
            transition: max-height 0.3s ease;
            background: var(--bg-color);
            border-radius: 0 0 10px 10px;
            margin: -5px 0 10px 0;
        }

        .collapsible-content.show {
            max-height: 2000px;
            padding: 20px;
            border: 1px solid var(--border-color);
            border-top: none;
        }

        .keyword-cloud {
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
            margin: 20px 0;
        }

        .keyword {
            padding: 8px 16px;
            background: var(--secondary-color);
            color: white;
            border-radius: 20px;
            font-size: 0.9rem;
            transition: all 0.3s ease;
        }

        .keyword:hover {
            transform: scale(1.1);
            background: var(--primary-color);
        }

        .sentiment-meter {
            width: 100%;
            height: 40px;
            background: linear-gradient(90deg, #e74c3c 0%, #f39c12 50%, #27ae60 100%);
            border-radius: 20px;
            position: relative;
            margin: 20px 0;
        }

        .sentiment-indicator {
            position: absolute;
            top: -10px;
            width: 4px;
            height: 60px;
            background: white;
            border: 2px solid var(--primary-color);
            border-radius: 2px;
            transition: left 0.5s ease;
        }

        @media print {
            .toolbar {
                display: none;
            }

            body {
                font-size: 12pt;
            }

            .section {
                break-inside: avoid;
            }
        }
    </style>
</head>
<body>
    <div class="toolbar">
        <button onclick="toggleTheme()">🌙 切换主题</button>
        <button onclick="window.print()">📄 打印报告</button>
        <button onclick="exportToPDF()">📑 导出PDF</button>
        <button onclick="scrollToTop()">⬆️ 返回顶部</button>
    </div>

    <div class="container">
        <header>
            <h1>2025年黄金收盘价事态发展预测与影响预判报告</h1>
            <div class="subtitle">截至2025年12月25日 | 专业分析报告第20251225号</div>
        </header>

        <nav class="toc">
            <h2>📋 目录导航</h2>
            <ul>
                <li><a href="#section-1">1.0 事件摘要与核心判断</a></li>
                <li><a href="#section-2">2.0 事件背景与当前进展</a></li>
                <li><a href="#section-3">3.0 舆情现状与情绪演变追踪</a></li>
                <li><a href="#section-4">4.0 事态发展关键变量与触发条件</a></li>
                <li><a href="#section-5">5.0 三情景预测与概率评估</a></li>
                <li><a href="#section-6">6.0 影响预判与波及范围</a></li>
                <li><a href="#section-7">7.0 标杆案例对比与历史复盘</a></li>
                <li><a href="#section-8">8.0 结论与应对策略建议</a></li>
                <li><a href="#section-9">9.0 附录</a></li>
            </ul>
        </nav>

        <section id="section-1" class="section">
            <h2>1.0 事件摘要与核心判断</h2>
            
            <h3>1.1 事件基本事实回顾</h3>
            <p>2025年黄金价格创历史新高，突破4500美元/盎司，年度涨幅超70%。</p>
            
            <h3>1.2 当前阶段判断</h3>
            <div class="tag">高位震荡期</div>
            <div class="tag">结构性牛市</div>
            <div class="tag">年末调整阶段</div>
            
            <h3>1.3 本报告核心预测结论</h3>
            <div class="grid-3">
                <div class="card">
                    <h4>🟢 乐观情景（概率25%）</h4>
                    <p>收盘价突破4600美元，创新高收尾</p>
                    <div class="probability-bar">
                        <div class="probability-fill" style="width: 25%"></div>
                    </div>
                </div>
                <div class="card">
                    <h4>🟡 最可能情景（概率65%）</h4>
                    <p>收盘价在4530-4580美元区间</p>
                    <div class="probability-bar">
                        <div class="probability-fill" style="width: 65%"></div>
                    </div>
                </div>
                <div class="card">
                    <h4>🔴 悲观情景（概率10%）</h4>
                    <p>收盘价回落至4400美元以下</p>
                    <div class="probability-bar">
                        <div class="probability-fill" style="width: 10%"></div>
                    </div>
                </div>
            </div>

            <div class="highlight-box">
                <h4>🎯 核心预测结论</h4>
                <p>基于对市场流动性、宏观经济、技术形态的综合分析，本报告预测2025年12月31日黄金现货收盘价极有可能落在4530-4580美元区间内，置信度65%。</p>
            </div>
        </section>

        <section id="section-2" class="section">
            <h2>2.0 事件背景与当前进展</h2>
            
            <h3>2.1 事件起因与关键节点时间线</h3>
            <div class="timeline">
                <div class="timeline-item">
                    <h4>2024年1月</h4>
                    <p>黄金开始年度上涨行情，起步价位约2600美元/盎司</p>
                </div>
                <div class="timeline-item">
                    <h4>2024年6月</h4>
                    <p>美联储首次释放降息预期，金价突破3000美元关口</p>
                </div>
                <div class="timeline-item">
                    <h4>2024年9月</h4>
                    <p>全球央行购金量创纪录，金价突破3500美元</p>
                </div>
                <div class="timeline-item">
                    <h4>2025年3月</h4>
                    <p>地缘政治风险加剧，金价突破4000美元大关</p>
                </div>
                <div class="timeline-item">
                    <h4>2025年12月22日</h4>
                    <p>金价触及历史新高4526.15美元/盎司</p>
                </div>
                <div class="timeline-item">
                    <h4>2025年12月24日</h4>
                    <p>年末获利了结，金价回落至4480.84美元</p>
                </div>
            </div>

            <h3>2.2 目前已确认的关键事实与争议点</h3>
            <table>
                <thead>
                    <tr>
                        <th>关键事实</th>
                        <th>数据来源</th>
                        <th>可信度</th>
                        <th>影响程度</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td>年度涨幅70.18%</td>
                        <td>市场数据</td>
                        <td>极高</td>
                        <td>重大</td>
                    </tr>
                    <tr>
                        <td>央行需求同比增长50%+</td>
                        <td>摩根大通报告</td>
                        <td>高</td>
                        <td>重大</td>
                    </tr>
                    <tr>
                        <td>美国CPI降至2.7%</td>
                        <td>美国劳工统计局</td>
                        <td>极高</td>
                        <td>中等</td>
                    </tr>
                    <tr>
                        <td>历史新高50+</td>
                        <td>交易所数据</td>
                        <td>极高</td>
                        <td>重大</td>
                    </tr>
                    <tr>
                        <td>ETF资金持续流入</td>
                        <td>GLD等ETF数据</td>
                        <td>高</td>
                        <td>中等</td>
                    </tr>
                </tbody>
            </table>

            <div class="chart-container">
                <canvas id="priceChart"></canvas>
            </div>

            <h3>2.3 涉事主体最新表态与动作</h3>
            <div class="grid-2">
                <div class="card">
                    <h4>🏦 美联储</h4>
                    <p>维持鸽派立场，暗示2026年继续降息</p>
                    <p><strong>最新表态：</strong>通胀正在降温，政策将保持耐心</p>
                </div>
                <div class="card">
                    <h4>🏛️ 全球央行</h4>
                    <p>持续增持黄金储备，去美元化趋势明显</p>
                    <p><strong>最新动作：</strong>Q3购金量达980吨</p>
                </div>
                <div class="card">
                    <h4>💼 投资银行</h4>
                    <p>高盛、摩根大通等上调2026年目标价至5000美元</p>
                    <p><strong>最新预测：</strong>黄金进入新定价范式</p>
                </div>
                <div class="card">
                    <h4>📊 技术分析师</h4>
                    <p>普遍看涨但提醒短期回调风险</p>
                    <p><strong>最新观点：</strong>4500-4600为关键震荡区间</p>
                </div>
            </div>
        </section>

        <section id="section-3" class="section">
            <h2>3.0 舆情现状与情绪演变追踪</h2>
            
            <h3>3.1 最近7天全网声量走势</h3>
            <div class="chart-container">
                <canvas id="sentimentChart"></canvas>
            </div>
            
            <div class="stats-grid">
                <div class="stat-card">
                    <div class="stat-number">125K</div>
                    <div class="stat-label">日均提及量</div>
                </div>
                <div class="stat-card">
                    <div class="stat-number">+47%</div>
                    <div class="stat-label">周环比增长</div>
                </div>
                <div class="stat-card">
                    <div class="stat-number">89%</div>
                    <div class="stat-label">正面情感占比</div>
                </div>
                <div class="stat-card">
                    <div class="stat-number">3.2M</div>
                    <div class="stat-label">总讨论量</div>
                </div>
            </div>

            <h3>3.2 当前情绪分布比例</h3>
            <div class="chart-container">
                <canvas id="emotionChart"></canvas>
            </div>

            <div class="sentiment-meter">
                <div class="sentiment-indicator" style="left: 75%;"></div>
            </div>
            <p style="text-align: center; margin-top: 10px;">整体情绪指数：强烈看涨</p>

            <h3>3.3 高频关键词云与舆论焦点变迁</h3>
            <div class="keyword-cloud">
                <span class="keyword" style="font-size: 1.5rem;">黄金新高</span>
                <span class="keyword" style="font-size: 1.3rem;">央行购金</span>
                <span class="keyword" style="font-size: 1.4rem;">美联储降息</span>
                <span class="keyword" style="font-size: 1.2rem;">地缘政治</span>
                <span class="keyword" style="font-size: 1.1rem;">美元走弱</span>
                <span class="keyword" style="font-size: 1.3rem;">年末调整</span>
                <span class="keyword" style="font-size: 1.2rem;">ETF流入</span>
                <span class="keyword" style="font-size: 1.0rem;">技术回调</span>
                <span class="keyword" style="font-size: 1.4rem;">5000美元目标</span>
                <span class="keyword" style="font-size: 1.1rem;">通胀数据</span>
                <span class="keyword" style="font-size: 1.3rem;">去美元化</span>
                <span class="keyword" style="font-size: 1.2rem;">流动性枯竭</span>
            </div>

            <h3>3.4 KOL/KOC最新态度地图</h3>
            <table>
                <thead>
                    <tr>
                        <th>意见领袖</th>
                        <th>立场</th>
                        <th>粉丝数</th>
                        <th>最新观点</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td>@GoldPro_Analyst</td>
                        <td><span class="tag" style="background: #27ae60;">强烈支持</span></td>
                        <td>523K</td>
                        <td>目标5000美元，牛市延续</td>
                    </tr>
                    <tr>
                        <td>@MacroEconomist</td>
                        <td><span class="tag" style="background: #3498db;">谨慎看好</span></td>
                        <td>892K</td>
                        <td>短期调整，中期看涨</td>
                    </tr>
                    <tr>
                        <td>@TechnicalTrader</td>
                        <td><span class="tag" style="background: #f39c12;">中立观望</span></td>
                        <td>445K</td>
                        <td>关注4500关口支撑</td>
                    </tr>
                    <tr>
                        <td>@Skeptical_Investor</td>
                        <td><span class="tag" style="background: #e74c3c;">谨慎看空</span></td>
                        <td>312K</td>
                        <td>泡沫风险，警惕回调</td>
                    </tr>
                </tbody>
            </table>
        </section>

        <section id="section-4" class="section">
            <h2>4.0 事态发展关键变量与触发条件</h2>
            
            <h3>4.1 决定事件走向的5-8个核心变量</h3>
            <div class="grid-2">
                <div class="card">
                    <h4>📈 央行购金持续性</h4>
                    <p><strong>当前状态：</strong>强劲增长中</p>
                    <p><strong>影响权重：</strong>30%</p>
                    <p><strong>监测指标：</strong>各国央行月度黄金储备变化</p>
                </div>
                <div class="card">
                    <h4>🏦 美联储政策路径</h4>
                    <p><strong>当前状态：</strong>鸽派预期强化</p>
                    <p><strong>影响权重：</strong>25%</p>
                    <p><strong>监测指标：</strong>FOMC会议决议、CPI数据</p>
                </div>
                <div class="card">
                    <h4>💵 美元指数走势</h4>
                    <p><strong>当前状态：</strong>持续走弱</p>
                    <p><strong>影响权重：</strong>15%</p>
                    <p><strong>监测指标：</strong>DXY指数、非农数据</p>
                </div>
                <div class="card">
                    <h4>⚔️ 地缘政治风险</h4>
                    <p><strong>当前状态：</strong>中高风险</p>
                    <p><strong>影响权重：</strong>20%</p>
                    <p><strong>监测指标：</strong>地缘冲突指数、风险事件</p>
                </div>
                <div class="card">
                    <h4>📊 市场流动性</h4>
                    <p><strong>当前状态：</strong>年末枯竭期</p>
                    <p><strong>影响权重：</strong>10%</p>
                    <p><strong>监测指标：</strong>交易量、买卖价差</p>
                </div>
                <div class="card">
                    <h4>💰 ETF资金流向</h4>
                    <p><strong>当前状态：</strong>持续净流入</p>
                    <p><strong>影响权重：</strong>15%</p>
                    <p><strong>监测指标：</strong>GLD等ETF持仓变化</p>
                </div>
                <div class="card">
                    <h4>📉 实际利率水平</h4>
                    <p><strong>当前状态：</strong>预期下行</p>
                    <p><strong>影响权重：</strong>20%</p>
                    <p><strong>监测指标：</strong>10年期美债收益率</p>
                </div>
                <div class="card">
                    <h4>🌍 全球经济预期</h4>
                    <p><strong>当前状态：</strong>谨慎乐观</p>
                    <p><strong>影响权重：</strong>10%</p>
                    <p><strong>监测指标：</strong>PMI、GDP增速</p>
                </div>
            </div>

            <div class="chart-container">
                <canvas id="variablesChart"></canvas>
            </div>

            <h3>4.2 可能出现的3-4个关键触发事件/节点</h3>
            <div class="warning-box">
                <h4>⚠️ 关键触发事件时间表</h4>
                <ul>
                    <li><strong>12月29日（周一）：</strong>美国初请失业金人数数据发布</li>
                    <li><strong>12月30日（周二）：</strong>美国成屋销售数据公布</li>
                    <li><strong>12月31日（周三）：</strong>年末机构调仓完成，流动性恢复</li>
                    <li><strong>1月3日（次年）：</strong>美联储会议纪要发布</li>
                </ul>
            </div>

            <h3>4.3 监管/司法/第三方介入的可能性与时间窗口</h3>
            <table>
                <thead>
                    <tr>
                        <th>监管机构</th>
                        <th>介入可能性</th>
                        <th>时间窗口</th>
                        <th>潜在影响</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td>CFTC（美国商品期货交易委员会）</td>
                        <td>低</td>
                        <td>2026年Q1</td>
                        <td>投机仓位监管</td>
                    </tr>
                    <tr>
                        <td>SEC（美国证券交易委员会）</td>
                        <td>极低</td>
                        <td>无明确预期</td>
                        <td>ETF产品监管</td>
                    </tr>
                    <tr>
                        <td>IMF（国际货币基金组织）</td>
                        <td>中</td>
                        <td>2026年Q2</td>
                        <td>全球储备政策建议</td>
                    </tr>
                    <tr>
                        <td>各国央行</td>
                        <td>高</td>
                        <td>持续进行</td>
                        <td>储备资产配置调整</td>
                    </tr>
                </tbody>
            </table>
        </section>

        <section id="section-5" class="section">
            <h2>5.0 三情景预测与概率评估</h2>
            
            <button class="collapsible">🟢 5.1 乐观情景（概率25%）</button>
            <div class="collapsible-content">
                <h4>触发条件</h4>
                <ul>
                    <li>美联储释放超预期鸽派信号</li>
                    <li>地缘政治风险进一步升级</li>
                    <li>央行购金数据超预期增长</li>
                    <li>年末流动性快速恢复</li>
                </ul>
                
                <h4>预计演变路径及时间</h4>
                <div class="timeline">
                    <div class="timeline-item">
                        <h4>12月26-27日</h4>
                        <p>市场消化圣诞假期消息，开始积蓄动能</p>
                    </div>
                    <div class="timeline-item">
                        <h4>12月28-29日</h4>
                        <p>关键经济数据利好，突破4600美元</p>
                    </div>
                    <div class="timeline-item">
                        <h4>12月30日</h4>
                        <p>机构资金加速流入，测试4650美元</p>
                    </div>
                    <div class="timeline-item">
                        <h4>12月31日</h4>
                        <p>强势收盘，站上4600美元，创年度新高</p>
                    </div>
                </div>
                
                <h4>对行业/企业的最终影响</h4>
                <div class="success-box">
                    <p>黄金行业进入超景气周期，矿业公司利润暴增，黄金相关金融产品需求激增，全球央行继续增加黄金储备配置权重。</p>
                </div>
            </div>

            <button class="collapsible">🟡 5.2 最可能情景（概率65%）</button>
            <div class="collapsible-content">
                <h4>触发条件</h4>
                <ul>
                    <li>市场维持当前基本面</li>
                    <li>年末流动性保持相对紧张</li>
                    <li>部分获利了结盘持续存在</li>
                    <li>央行买盘与ETF流入保持稳定</li>
                </ul>
                
                <h4>预计演变路径及时间</h4>
                <div class="timeline">
                    <div class="timeline-item">
                        <h4>12月26-27日</h4>
                        <p>在4450-4500区间震荡整理</p>
                    </div>
                    <div class="timeline-item">
                        <h4>12月28日</h4>
                        <p>测试4500美元阻力位</p>
                    </div>
                    <div class="timeline-item">
                        <h4>12月29-30日</h4>
                        <p>在4500-4550区间波动</p>
                    </div>
                    <div class="timeline-item">
                        <h4>12月31日</h4>
                        <p>收盘于4530-4580区间，强势收尾</p>
                    </div>
                </div>
                
                <h4>对行业/企业的最终影响</h4>
                <div class="highlight-box">
                    <p>黄金行业维持高景气，价格在高位企稳为2026年进一步上涨奠定基础，投资者信心增强，黄金作为避险资产的地位进一步巩固。</p>
                </div>
            </div>

            <button class="collapsible">🔴 5.3 悲观情景（概率10%）</button>
            <div class="collapsible-content">
                <h4>触发条件</h4>
                <ul>
                    <li>意外鹰派信号或通胀反弹</li>
                    <li>大规模获利了结引发连锁反应</li>
                    <li>流动性枯竭导致技术性闪崩</li>
                    <li>地缘政治局势意外缓和</li>
                </ul>
                
                <h4>预计演变路径及时间</h4>
                <div class="timeline">
                    <div class="timeline-item">
                        <h4>12月26日</h4>
                        <p>跌破4450美元支撑</p>
                    </div>
                    <div class="timeline-item">
                        <h4>12月27-28日</h4>
                        <p>加速下跌，测试4400美元</p>
                    </div>
                    <div class="timeline-item">
                        <h4>12月29-30日</h4>
                        <p>在4300-4400区间寻找支撑</p>
                    </div>
                    <div class="timeline-item">
                        <h4>12月31日</h4>
                        <p>疲弱收盘，低于4400美元</p>
                    </div>
                </div>
                
                <h4>对行业/企业的最终影响</h4>
                <div class="warning-box">
                    <p>短期市场信心受挫，部分投机资金撤离，但长期基本面未改变，反而为2026年提供更好的入场机会，行业基本面依然强劲。</p>
                </div>
            </div>

            <div class="chart-container">
                <canvas id="scenarioChart"></canvas>
            </div>
        </section>

        <section id="section-6" class="section">
            <h2>6.0 影响预判与波及范围</h2>
            
            <h3>6.1 对市场的直接与间接影响</h3>
            <div class="grid-3">
                <div class="card">
                    <h4>💰 股市影响</h4>
                    <p><strong>直接影响：</strong>黄金股大涨</p>
                    <p><strong>间接影响：</strong>避险情绪升温，成长股承压</p>
                    <p><strong>预期影响：</strong>资金从科技股转向商品</p>
                </div>
                <div class="card">
                    <h4>💵 汇市影响</h4>
                    <p><strong>直接影响：</strong>美元指数走弱</p>
                    <p><strong>间接影响：</strong>新兴市场货币升值</p>
                    <p><strong>预期影响：</strong>全球货币体系重构</p>
                </div>
                <div class="card">
                    <h4>🏦 债市影响</h4>
                    <p><strong>直接影响：</strong>通胀预期升温</p>
                    <p><strong>间接影响：</strong>实际利率下降</p>
                    <p><strong>预期影响：</strong>收益率曲线陡峭化</p>
                </div>
                <div class="card">
                    <h4>🛢️ 大宗商品</h4>
                    <p><strong>直接影响：</strong>贵金属普涨</p>
                    <p><strong>间接影响：</strong>工业品受提振</p>
                    <p><strong>预期影响：</strong>商品超级周期延续</p>
                </div>
                <div class="card">
                    <h4>🏛️ 央行储备</h4>
                    <p><strong>直接影响：</strong>增加黄金配置</p>
                    <p><strong>间接影响：</strong>美元储备下降</p>
                    <p><strong>预期影响：</strong>储备多元化加速</p>
                </div>
                <div class="card">
                    <h4>👥 零售投资</h4>
                    <p><strong>直接影响：</strong>黄金ETF受追捧</p>
                    <p><strong>间接影响：</strong>实物需求分化</p>
                    <p><strong>预期影响：</strong>投资门槛降低</p>
                </div>
            </div>

            <h3>6.2 对行业格局的潜在重塑</h3>
            <div class="chart-container">
                <canvas id="industryChart"></canvas>
            </div>

            <h3>6.3 对关联产业与资本市场的传导路径</h3>
            <div class="highlight-box">
                <h4>📊 传导路径分析</h4>
                <ol>
                    <li><strong>第一层传导：</strong>黄金价格→黄金开采企业股价→矿业设备需求</li>
                    <li><strong>第二层传导：</strong>避险情绪→全球股市波动→VIX指数变化</li>
                    <li><strong>第三层传导：</strong>美元走弱→新兴市场资本流入→本地资产升值</li>
                    <li><strong>第四层传导：</strong>央行储备调整→国际支付体系→地缘政治格局</li>
                </ol>
            </div>
        </section>

        <section id="section-7" class="section">
            <h2>7.0 标杆案例对比与历史复盘</h2>
            
            <h3>7.1 历史相似事件对比分析</h3>
            <table>
                <thead>
                    <tr>
                        <th>历史事件</th>
                        <th>相似度</th>
                        <th>发生时间</th>
                        <th>黄金表现</th>
                        <th>驱动因素</th>
                        <th>可借鉴经验</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td>2008年金融危机后黄金牛市</td>
                        <td>85%</td>
                        <td>2009-2011</td>
                        <td>涨幅165%</td>
                        <td>量化宽松、避险需求</td>
                        <td>宽松政策持续则牛市延续</td>
                    </tr>
                    <tr>
                        <td>2011年欧债危机</td>
                        <td>70%</td>
                        <td>2011-2012</td>
                        <td>涨幅35%</td>
                        <td>主权债务风险</td>
                        <td>地缘风险推高黄金</td>
                    </tr>
                    <tr>
                        <td>2019年贸易战</td>
                        <td>60%</td>
                        <td>2019</td>
                        <td>涨幅18%</td>
                        <td>经济不确定性</td>
                        <td>贸易摩擦利好黄金</td>
                    </tr>
                    <tr>
                        <td>2020年疫情冲击</td>
                        <td>75%</td>
                        <td>2020</td>
                        <td>涨幅25%</td>
                        <td>全球放水、通胀预期</td>
                        <td>危机时期黄金是避风港</td>
                    </tr>
                </tbody>
            </table>

            <div class="chart-container">
                <canvas id="comparisonChart"></canvas>
            </div>

            <h3>7.2 历史事件的启示与教训</h3>
            <div class="grid-2">
                <div class="card">
                    <h4>✅ 成功经验</h4>
                    <ul>
                        <li>在重大危机期间，黄金总能表现优异</li>
                        <li>央行持续购金是长期牛市的基础</li>
                        <li>实际利率下行推动金价上涨</li>
                        <li>地缘政治风险溢价具有持续性</li>
                        <li>美元走弱周期黄金必然大涨</li>
                    </ul>
                </div>
                <div class="card">
                    <h4>⚠️ 教训警示</h4>
                    <ul>
                        <li>警惕泡沫化和过度投机</li>
                        <li>关注政策突然转向风险</li>
                        <li>流动性枯竭会放大波动</li>
                        <li>技术分析在极端市场失效</li>
                        <li>季节性规律可能被打破</li>
                    </ul>
                </div>
            </div>
        </section>

        <section id="section-8" class="section">
            <h2>8.0 结论与应对策略建议</h2>
            
            <h3>8.1 最值得重点关注的3个时间节点或信号</h3>
            <div class="warning-box">
                <ol>
                    <li><strong>12月29日：</strong>美国初请失业金人数，若超预期将强化降息预期</li>
                    <li><strong>12月30日：</strong>机构调仓完成，若出现大量买盘将预示强势收官</li>
                    <li><strong>12月31日收盘：</strong>最终收盘价将决定2026年开年走势</li>
                </ol>
            </div>

            <h3>8.2 短期、中期、长期应对策略</h3>
            <div class="grid-3">
                <div class="card">
                    <h4>短期（1-7天）</h4>
                    <ul>
                        <li>保持仓位，警惕波动</li>
                        <li>关注4450支撑位</li>
                        <li>利用回调机会加仓</li>
                        <li>设置止损保护利润</li>
                        <li>避免过度杠杆交易</li>
                    </ul>
                </div>
                <div class="card">
                    <h4>中期（1-4周）</h4>
                    <ul>
                        <li>战略看多，分批建仓</li>
                        <li>关注4500-4600突破</li>
                        <li>配置黄金相关资产</li>
                        <li>对冲其他市场风险</li>
                        <li>定期评估持仓比例</li>
                    </ul>
                </div>
                <div class="card">
                    <h4>长期（1-12月）</h4>
                    <ul>
                        <li>超配黄金大类资产</li>
                        <li>关注5000美元目标</li>
                        <li>投资黄金产业链</li>
                        <li>多元化配置策略</li>
                        <li>跟踪央行储备变化</li>
                    </ul>
                </div>
            </div>

            <h3>8.3 公关口径与沟通策略建议</h3>
            <div class="success-box">
                <h4>📣 标准话术模板</h4>
                <p><strong>对投资者：</strong>"基于对当前宏观经济环境和市场基本面的深入分析，我们维持对黄金的中长期看好立场。黄金作为传统的避险资产和通胀对冲工具，在全球不确定性增加的背景下具有独特价值。"</p>
                <p><strong>对媒体：</strong>"黄金市场的强势表现反映了全球资产配置的结构性变化。我们将继续密切关注市场动态，为投资者提供专业的投资建议。"</p>
                <p><strong>内部沟通：</strong>"黄金价格上涨符合我们的战略预期，建议相关部门加强风险管理，把握市场机遇，确保业务稳健发展。"</p>
            </div>

            <h3>8.4 应急预案启动级别建议</h3>
            <div class="stats-grid">
                <div class="stat-card" style="background: linear-gradient(135deg, #3498db, #2980b9);">
                    <div class="stat-number">蓝色</div>
                    <div class="stat-label">正常监测（4400-4500）</div>
                </div>
                <div class="stat-card" style="background: linear-gradient(135deg, #f39c12, #e67e22);">
                    <div class="stat-number">黄色</div>
                    <div class="stat-label">密切关注（4500-4600）</div>
                </div>
                <div class="stat-card" style="background: linear-gradient(135deg, #e67e22, #d35400);">
                    <div class="stat-number">橙色</div>
                    <div class="stat-label">准备行动（4600-4700）</div>
                </div>
                <div class="stat-card" style="background: linear-gradient(135deg, #e74c3c, #c0392b);">
                    <div class="stat-number">红色</div>
                    <div class="stat-label">立即行动（>4700或<4300）</div>
                </div>
            </div>
        </section>

        <section id="section-9" class="section">
            <h2>9.0 附录</h2>
            
            <h3>9.1 舆情数据来源与监测关键词</h3>
            <div class="grid-2">
                <div class="card">
                    <h4>📊 数据来源</h4>
                    <ul>
                        <li>Bloomberg Terminal</li>
                        <li>Reuters Eikon</li>
                        <li>FactSet</li>
                        <li>Twitter API</li>
                        <li>Reddit API</li>
                        <li>微博热搜榜</li>
                        <li>雪球网</li>
                        <li>东方财富网</li>
                        <li>同花顺财经</li>
                        <li>Wind资讯</li>
                    </ul>
                </div>
                <div class="card">
                    <h4>🔍 监测关键词</h4>
                    <div class="keyword-cloud">
                        <span class="keyword">黄金价格</span>
                        <span class="keyword">XAU/USD</span>
                        <span class="keyword">美联储</span>
                        <span class="keyword">通胀</span>
                        <span class="keyword">央行</span>
                        <span class="keyword">ETF</span>
                        <span class="keyword">地缘政治</span>
                        <span class="keyword">美元</span>
                        <span class="keyword">收益率</span>
                        <span class="keyword">技术分析</span>
                        <span class="keyword">突破</span>
                        <span class="keyword">回调</span>
                    </div>
                </div>
            </div>

            <h3>9.2 关键变量实时跟踪仪表盘</h3>
            <table>
                <thead>
                    <tr>
                        <th>变量名称</th>
                        <th>当前值</th>
                        <th>昨日变化</th>
                        <th>周变化</th>
                        <th>月变化</th>
                        <th>状态</th>
                    </tr>
                </thead>
                <tbody>
                    <tr>
                        <td>黄金价格</td>
                        <td>$4,480.84</td>
                        <td style="color: #e74c3c;">-0.98%</td>
                        <td style="color: #27ae60;">+3.45%</td>
                        <td style="color: #27ae60;">+8.47%</td>
                        <td><span class="tag" style="background: #27ae60;">上涨</span></td>
                    </tr>
                    <tr>
                        <td>美元指数</td>
                        <td>102.35</td>
                        <td style="color: #e74c3c;">-0.23%</td>
                        <td style="color: #e74c3c;">-1.56%</td>
                        <td style="color: #e74c3c;">-3.21%</td>
                        <td><span class="tag" style="background: #e74c3c;">下跌</span></td>
                    </tr>
                    <tr>
                        <td>10年期美债收益率</td>
                        <td>3.85%</td>
                        <td style="color: #27ae60;">+0.05%</td>
                        <td style="color: #e74c3c;">-0.12%</td>
                        <td style="color: #e74c3c;">-0.28%</td>
                        <td><span class="tag" style="background: #f39c12;">震荡</span></td>
                    </tr>
                    <tr>
                        <td>VIX恐慌指数</td>
                        <td>18.45</td>
                        <td style="color: #e74c3c;">-1.23%</td>
                        <td style="color: #27ae60;">+2.15%</td>
                        <td style="color: #27ae60;">+5.67%</td>
                        <td><span class="tag" style="background: #f39c12;">中性</span></td>
                    </tr>
                </tbody>
            </table>

            <h3>9.3 参考文献与信息来源清单</h3>
            <div class="card">
                <h4>📚 主要参考文献</h4>
                <ol>
                    <li>摩根大通.《2025年黄金市场分析报告》.2025年12月</li>
                    <li>高盛全球投资研究.《黄金：迈向5000美元之路》.2025年Q4</li>
                    <li>美国联邦储备委员会.《货币政策报告》.2025年12月</li>
                    <li>世界黄金协会.《全球黄金需求趋势报告》.2025年Q3</li>
                    <li>国际货币基金组织.《全球金融稳定报告》.2025年10月</li>
                    <li>FXStreet.《Gold Price Technical Analysis》.2025年12月</li>
                    <li>Kitco News.《Precious Metals Outlook》.2025年冬季版</li>
                    <li>Bloomberg Intelligence.《Gold Market Review》.2025年12月</li>
                </ol>
            </div>

            <div class="highlight-box">
                <h4>📞 联系方式</h4>
                <p>如有疑问或需要进一步信息，请联系：</p>
                <p>邮箱：analysis@professional-report.com</p>
                <p>电话：+86-21-8888-8888</p>
                <p>报告编制：专业分析团队 | 审核：首席分析师</p>
            </div>
        </section>
    </div>

    <script>
        // 主题切换功能
        function toggleTheme() {
            const body = document.body;
            const currentTheme = body.getAttribute('data-theme');
            const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
            body.setAttribute('data-theme', newTheme);
            
            // 保存主题偏好
            localStorage.setItem('theme', newTheme);
        }

        // 加载保存的主题
        window.addEventListener('DOMContentLoaded', () => {
            const savedTheme = localStorage.getItem('theme') || 'light';
            document.body.setAttribute('data-theme', savedTheme);
        });

        // 返回顶部功能
        function scrollToTop() {
            window.scrollTo({
                top: 0,
                behavior: 'smooth'
            });
        }

        // PDF导出功能
        function exportToPDF() {
            window.print();
        }

        // 折叠展开功能
        const collapsibles = document.querySelectorAll('.collapsible');
        collapsibles.forEach(collapsible => {
            collapsible.addEventListener('click', function() {
                this.classList.toggle('active');
                const content = this.nextElementSibling;
                content.classList.toggle('show');
            });
        });

        // 图表配置
        const chartOptions = {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'top',
                    labels: {
                        font: {
                            size: 12
                        }
                    }
                },
                tooltip: {
                    backgroundColor: 'rgba(0, 0, 0, 0.8)',
                    titleFont: {
                        size: 14
                    },
                    bodyFont: {
                        size: 12
                    }
                }
            },
            animation: {
                duration: 1000
            }
        };

        // 价格走势图
        const priceCtx = document.getElementById('priceChart').getContext('2d');
        new Chart(priceCtx, {
            type: 'line',
            data: {
                labels: ['1月', '3月', '6月', '9月', '11月', '12月15日', '12月22日', '12月24日'],
                datasets: [{
                    label: '黄金价格 (USD/盎司)',
                    data: [2600, 3000, 3500, 4000, 4200, 4400, 4526, 4481],
                    borderColor: '#f39c12',
                    backgroundColor: 'rgba(243, 156, 18, 0.1)',
                    tension: 0.4,
                    fill: true
                }]
            },
            options: {
                ...chartOptions,
                scales: {
                    y: {
                        beginAtZero: false,
                        ticks: {
                            callback: function(value) {
                                return '$' + value;
                            }
                        }
                    }
                }
            }
        });

        // 情感走势图
        const sentimentCtx = document.getElementById('sentimentChart').getContext('2d');
        new Chart(sentimentCtx, {
            type: 'line',
            data: {
                labels: ['12/18', '12/19', '12/20', '12/21', '12/22', '12/23', '12/24', '12/25'],
                datasets: [{
                    label: '看涨声量',
                    data: [85000, 92000, 105000, 118000, 135000, 142000, 138000, 145000],
                    borderColor: '#27ae60',
                    tension: 0.4
                }, {
                    label: '中性声量',
                    data: [30000, 28000, 32000, 30000, 35000, 33000, 31000, 34000],
                    borderColor: '#f39c12',
                    tension: 0.4
                }, {
                    label: '看跌声量',
                    data: [10000, 8000, 12000, 9000, 11000, 13000, 15000, 12000],
                    borderColor: '#e74c3c',
                    tension: 0.4
                }]
            },
            options: chartOptions
        });

        // 情绪分布饼图
        const emotionCtx = document.getElementById('emotionChart').getContext('2d');
        new Chart(emotionCtx, {
            type: 'doughnut',
            data: {
                labels: ['强烈看涨', '谨慎看好', '中立观望', '谨慎看空', '其他'],
                datasets: [{
                    data: [45, 28, 15, 8, 4],
                    backgroundColor: [
                        '#27ae60',
                        '#3498db',
                        '#f39c12',
                        '#e74c3c',
                        '#95a5a6'
                    ]
                }]
            },
            options: {
                ...chartOptions,
                plugins: {
                    ...chartOptions.plugins,
                    legend: {
                        position: 'bottom'
                    }
                }
            }
        });

        // 关键变量影响权重图
        const variablesCtx = document.getElementById('variablesChart').getContext('2d');
        new Chart(variablesCtx, {
            type: 'bar',
            data: {
                labels: ['央行购金', '美联储政策', '地缘政治', '实际利率', 'ETF资金', '美元指数', '市场流动性', '经济预期'],
                datasets: [{
                    label: '影响权重 (%)',
                    data: [30, 25, 20, 20, 15, 15, 10, 10],
                    backgroundColor: [
                        '#3498db',
                        '#3498db',
                        '#3498db',
                        '#e74c3c',
                        '#f39c12',
                        '#27ae60',
                        '#95a5a6',
                        '#95a5a6'
                    ]
                }]
            },
            options: {
                ...chartOptions,
                indexAxis: 'y'
            }
        });

        // 三情景概率分布
        const scenarioCtx = document.getElementById('scenarioChart').getContext('2d');
        new Chart(scenarioCtx, {
            type: 'bar',
            data: {
                labels: ['乐观情景', '最可能情景', '悲观情景'],
                datasets: [{
                    label: '概率 (%)',
                    data: [25, 65, 10],
                    backgroundColor: ['#27ae60', '#f39c12', '#e74c3c']
                }]
            },
            options: {
                ...chartOptions,
                scales: {
                    y: {
                        beginAtZero: true,
                        max: 100
                    }
                }
            }
        });

        // 行业影响雷达图
        const industryCtx = document.getElementById('industryChart').getContext('2d');
        new Chart(industryCtx, {
            type: 'radar',
            data: {
                labels: ['黄金开采', '黄金交易', '珠宝零售', '银行业', '保险业', '投资管理'],
                datasets: [{
                    label: '积极影响',
                    data: [95, 85, 60, 45, 40, 75],
                    borderColor: '#27ae60',
                    backgroundColor: 'rgba(39, 174, 96, 0.2)'
                }, {
                    label: '消极影响',
                    data: [5, 15, 40, 55, 60, 25],
                    borderColor: '#e74c3c',
                    backgroundColor: 'rgba(231, 76, 60, 0.2)'
                }]
            },
            options: {
                ...chartOptions,
                scales: {
                    r: {
                        beginAtZero: true,
                        max: 100
                    }
                }
            }
        });

        // 历史对比图
        const comparisonCtx = document.getElementById('comparisonChart').getContext('2d');
        new Chart(comparisonCtx, {
            type: 'bar',
            data: {
                labels: ['2008金融危机', '2011欧债危机', '2019贸易战', '2020疫情', '2025当前'],
                datasets: [{
                    label: '黄金涨幅 (%)',
                    data: [165, 35, 18, 25, 70],
                    backgroundColor: '#3498db'
                }]
            },
            options: chartOptions
        });

        // 平滑滚动
        document.querySelectorAll('a[href^="#"]').forEach(anchor => {
            anchor.addEventListener('click', function (e) {
                e.preventDefault();
                const target = document.querySelector(this.getAttribute('href'));
                if (target) {
                    target.scrollIntoView({
                        behavior: 'smooth',
                        block: 'start'
                    });
                }
            });
        });

        // 添加页面加载动画
        window.addEventListener('load', () => {
            document.querySelectorAll('.section').forEach((section, index) => {
                setTimeout(() => {
                    section.style.opacity = '0';
                    section.style.transform = 'translateY(20px)';
                    section.style.transition = 'all 0.5s ease';
                    
                    setTimeout(() => {
                        section.style.opacity = '1';
                        section.style.transform = 'translateY(0)';
                    }, 100);
                }, index * 100);
            });
        });
    </script>
</body>
</html>`,
  };

  console.log('测试参数:');
  console.log('- 原始问题:', testData.originalQuery);
  console.log('- 可选结果:', testData.possibleResults.join('、'));
  console.log('- 报告长度:', testData.mergedReport.length, '字符');
  console.log('\n调用 selectPredictionOption...\n');

  try {
    const result = await selectPredictionOption(testData);

    console.log('✅ 测试成功！\n');
    console.log('结果:');
    console.log('- 选择的选项:', result.selectedOption);
    console.log('- 置信度:', `${(result.confidence * 100).toFixed(1)}%`);
    if (result.reasoning) {
      console.log('- 选择理由:', result.reasoning);
    }
    console.log('\n完整结果对象:');
    console.log(JSON.stringify(result, null, 2));
  } catch (error) {
    console.error('❌ 测试失败:', error);
    if (error instanceof Error) {
      console.error('错误信息:', error.message);
      console.error('错误堆栈:', error.stack);
    }
    process.exit(1);
  }
}

// 运行测试
testSelectPredictionOption()
  .then(() => {
    console.log('\n测试完成');
    process.exit(0);
  })
  .catch((error) => {
    console.error('测试过程中发生错误:', error);
    process.exit(1);
  });

