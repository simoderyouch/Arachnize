# Arachnize Architecture - Eraser.io Prompt

## System Overview
Arachnize is a web scraping and automation workflow platform with FastAPI backend and Next.js frontend, using Redis for job queuing, PostgreSQL for persistence, and Playwright for browser automation.

## Frontend Architecture (Next.js/React/TypeScript)

### Pages & Routes
- `/home` - Dashboard with analytics (StatsCard, ExecutionStatusChart)
- `/workflows` - Workflow management (UserWorkflows, CreateWorkflowDialog, WorkflowCard)
- `/workflow/editor/[workflowId]` - Visual workflow editor (FlowEditor with React Flow)
- `/workflow/runs/[workflowId]` - Execution history (ExecutionsTable)
- `/workflow/runs/[workflowId]/[executionId]` - Execution details (ExecutionViewer, PhaseStatusBadge)
- `/credentials` - Credential management

### API Integration Layer
- `lib/api/client.ts` - ApiClient class with all backend methods
- `lib/api/provider.tsx` - React context with Clerk auth integration
- `lib/api/server.ts` - Server-side API client for Next.js actions
- Next.js API routes: `/app/api/workflows/execute`, `/app/api/executions/[id]/status`, `/app/api/executions/[id]/phases`, `/app/api/executions/[id]/stop`, `/app/api/workflows/cron`

### Server Actions
- `actions/workflows/*` - CRUD operations (create, update, delete, duplicate, publish, get)
- `actions/runWorkflow.ts` - Execute workflow
- `actions/credentials.ts` - Credential management
- `actions/analytics.ts` - Analytics queries

### Key Components
- FlowEditor - React Flow visual editor
- NodeComponent - Workflow task nodes
- Topbar (SaveButton, ExecuteButton, PublishButton)
- ExecutionViewer - Real-time execution monitoring

## Backend Architecture (FastAPI/Python)

### Main Application
- `app/main.py` - FastAPI app with CORS, lifespan management, router registration

### Authentication
- `app/auth.py` - JWT validation, `get_current_user_id` dependency
- Clerk JWT tokens in Authorization header

### API Endpoints

**Workflows (`/api/workflows`):**
- `POST /` - Create workflow
- `GET /` - Get user workflows (paginated)
- `GET /{id}` - Get workflow
- `PUT /{id}` - Update workflow
- `DELETE /{id}` - Delete workflow
- `POST /{id}/execute` - Execute workflow (queues to Redis)
- `POST /{id}/duplicate` - Duplicate workflow
- `POST /{id}/publish` - Publish workflow

**Executions (`/api/executions`):**
- `GET /execute?workflowId={id}` - Execute by ID (API secret auth)
- `GET /{id}/status` - Get execution status with Redis job info
- `GET /{id}/progress` - Get execution progress with phases
- `GET /{id}` - Get execution details
- `GET /{id}/phases` - Get execution with phases
- `GET /{id}/logs` - Get execution logs
- `POST /{id}/stop` - Stop execution
- `POST /{id}/cancel` - Cancel execution (Redis)
- `GET /workflow/{id}` - Get workflow executions
- `POST /workflow/{id}/execute-async` - Execute async (Redis queue)
- `GET /queue/stats` - Queue statistics

**Credentials (`/api/credentials`):**
- `POST /` - Create credential
- `GET /` - Get user credentials
- `DELETE /{id}` - Delete credential

**Analytics (`/api/analytics`):**
- `GET /periods` - Available time periods
- `GET /stats?period={period}` - Execution statistics
- `GET /execution-stats?period={period}` - Execution stats over time

**Monitoring (`/api/monitoring`):**
- `GET /health` - System health
- `GET /workers` - Worker status
- `GET /queues` - Queue metrics
- `GET /metrics?hours={hours}` - Performance metrics
- `GET /errors?hours={hours}` - Error summary
- `GET /dashboard` - Dashboard data

### Service Layer
- `services/workflow_service.py` - Workflow CRUD
- `services/execution_service.py` - Execution management, Redis queuing
- `services/credential_service.py` - Credential management
- `services/analytics_service.py` - Analytics aggregation
- `services/monitoring_service.py` - System monitoring
- `services/redis_service.py` - Redis job queue
- `services/auth_service.py` - Auth and API secrets
- `services/error_handling.py` - Error classification, retry logic

## Execution Engine

### Workflow Executor
- `executor/workflow_executor.py` - Main execution engine
  - WorkflowEnvironment - Manages browser, page, playwright
  - Sequential phase execution
  - Error handling with retries and circuit breakers
  - Resource cleanup

### Task Executors
- `launch_browser_executor.py` - Launch browser
- `navigate_url_executor.py` - Navigate to URL
- `click_element_executor.py` - Click element
- `fill_input_executor.py` - Fill input
- `extract_text_executor.py` - Extract text
- `wait_element_executor.py` - Wait for element
- `page_to_html_executor.py` - Page to HTML

### Job Processing
- `job_queue.py` - Job priorities (LOW, NORMAL, HIGH, URGENT)
- `task_processor.py` - Background worker (consumes Redis)
- `services/redis_service.py` - Redis operations

## Data Layer

### Database (PostgreSQL)
- Workflow - Workflow definitions
- WorkflowExecution - Execution records
- ExecutionPhase - Phase execution records
- ExecutionLog - Log entries
- Credential - Encrypted user credentials

### Infrastructure
- Redis - Job queue, worker monitoring, queue stats
- Clerk - Authentication provider
- Playwright - Browser automation

## Key Data Flows

### Workflow Execution Flow:
1. User clicks Execute → Frontend calls Next.js API route
2. Next.js route → Backend `POST /api/executions/workflow/{id}/execute-async`
3. ExecutionService creates DB record, enqueues Redis job
4. Task processor picks up job, calls WorkflowExecutor
5. WorkflowExecutor runs phases using task executors
6. Phases update ExecutionPhase and ExecutionLog in DB
7. Frontend polls `GET /api/executions/{id}/status`

### Workflow Creation Flow:
1. User edits in FlowEditor → Saves
2. Frontend action → `apiClient.updateWorkflow()`
3. Backend `PUT /api/workflows/{id}` → WorkflowService updates DB

### Authentication Flow:
1. Clerk provides JWT → Frontend stores token
2. Frontend includes token in Authorization header
3. Backend `get_current_user_id` extracts user_id from JWT

## Diagram Structure

Create a layered diagram showing:

1. **Frontend Layer**: Pages, components, API client, server actions
2. **API Gateway**: Next.js API routes
3. **Backend Layer**: FastAPI routers, services
4. **Execution Layer**: Workflow executor, task executors
5. **Data Layer**: PostgreSQL, Redis
6. **External Services**: Clerk, Playwright

Use arrows showing:
- HTTP requests (methods and paths)
- Database queries
- Redis operations
- Execution flow
- Authentication flow

Label all endpoints with HTTP methods and paths. Show data flow direction and component responsibilities.

