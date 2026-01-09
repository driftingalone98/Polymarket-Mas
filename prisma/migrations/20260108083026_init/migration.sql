-- CreateTable
CREATE TABLE "users" (
    "id" SERIAL NOT NULL,
    "username" TEXT NOT NULL,
    "password" TEXT NOT NULL,
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMP(3) NOT NULL,

    CONSTRAINT "users_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "opportunities" (
    "id" SERIAL NOT NULL,
    "polymarketId" TEXT NOT NULL,
    "title" TEXT NOT NULL,
    "possibleResults" TEXT[] DEFAULT ARRAY['是', '否']::TEXT[],
    "lastRunTime" TIMESTAMP(3),
    "confidence" DOUBLE PRECISION,
    "lastSelectedOption" TEXT,
    "runStatus" TEXT NOT NULL DEFAULT 'idle',
    "lastRunNewsCount" INTEGER,
    "lastRunDataSource" TEXT,
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMP(3) NOT NULL,

    CONSTRAINT "opportunities_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "opportunity_runs" (
    "id" SERIAL NOT NULL,
    "opportunityId" INTEGER NOT NULL,
    "runTime" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "confidence" DOUBLE PRECISION,
    "selectedOption" TEXT,
    "runStatus" TEXT NOT NULL DEFAULT 'running',
    "newsCount" INTEGER,
    "dataSource" TEXT,
    "report" TEXT,
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMP(3) NOT NULL,

    CONSTRAINT "opportunity_runs_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "opportunity_agent_runs" (
    "id" SERIAL NOT NULL,
    "runId" INTEGER NOT NULL,
    "source" TEXT NOT NULL,
    "runStatus" TEXT NOT NULL DEFAULT 'running',
    "newsCount" INTEGER,
    "dataSource" TEXT,
    "report" TEXT,
    "streamlitUrl" TEXT,
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" TIMESTAMP(3) NOT NULL,

    CONSTRAINT "opportunity_agent_runs_pkey" PRIMARY KEY ("id")
);

-- CreateTable
CREATE TABLE "agent_run_logs" (
    "id" SERIAL NOT NULL,
    "agentRunId" INTEGER NOT NULL,
    "logLevel" TEXT NOT NULL DEFAULT 'info',
    "message" TEXT NOT NULL,
    "shouldDisplay" BOOLEAN NOT NULL DEFAULT false,
    "timestamp" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "createdAt" TIMESTAMP(3) NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT "agent_run_logs_pkey" PRIMARY KEY ("id")
);

-- CreateIndex
CREATE UNIQUE INDEX "users_username_key" ON "users"("username");

-- CreateIndex
CREATE UNIQUE INDEX "opportunities_polymarketId_key" ON "opportunities"("polymarketId");

-- CreateIndex
CREATE INDEX "opportunity_runs_opportunityId_idx" ON "opportunity_runs"("opportunityId");

-- CreateIndex
CREATE INDEX "opportunity_runs_runTime_idx" ON "opportunity_runs"("runTime");

-- CreateIndex
CREATE INDEX "opportunity_agent_runs_runId_idx" ON "opportunity_agent_runs"("runId");

-- CreateIndex
CREATE INDEX "agent_run_logs_agentRunId_idx" ON "agent_run_logs"("agentRunId");

-- CreateIndex
CREATE INDEX "agent_run_logs_timestamp_idx" ON "agent_run_logs"("timestamp");

-- CreateIndex
CREATE INDEX "agent_run_logs_logLevel_idx" ON "agent_run_logs"("logLevel");

-- CreateIndex
CREATE INDEX "agent_run_logs_shouldDisplay_idx" ON "agent_run_logs"("shouldDisplay");

-- AddForeignKey
ALTER TABLE "opportunity_runs" ADD CONSTRAINT "opportunity_runs_opportunityId_fkey" FOREIGN KEY ("opportunityId") REFERENCES "opportunities"("id") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "opportunity_agent_runs" ADD CONSTRAINT "opportunity_agent_runs_runId_fkey" FOREIGN KEY ("runId") REFERENCES "opportunity_runs"("id") ON DELETE CASCADE ON UPDATE CASCADE;

-- AddForeignKey
ALTER TABLE "agent_run_logs" ADD CONSTRAINT "agent_run_logs_agentRunId_fkey" FOREIGN KEY ("agentRunId") REFERENCES "opportunity_agent_runs"("id") ON DELETE CASCADE ON UPDATE CASCADE;
