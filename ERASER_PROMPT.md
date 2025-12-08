# Arachnize Architecture Diagram Prompt for Eraser.io

Use this prompt in app.eraser.io to generate a comprehensive architecture diagram:

---

## System Overview
Create a detailed architecture diagram for "Arachnize" - a web scraping and automation workflow platform with a FastAPI backend and Next.js frontend. The system uses Redis for job queuing, PostgreSQL for data persistence, and Playwright for browser automation.

## Architecture Layers

### 1. Frontend Layer (Next.js/React/TypeScript)

**Authentication:**
- Clerk authentication service
- JWT token-based auth
- Protected routes using middleware

**Main Application Pages:**
- `/home` - Dashboard with analytics (StatsCard, ExecutionStatusChart, PeriodSelector)
- `/workflows` - Workflow management page (UserWorkflows component, CreateWorkflowDialog, WorkflowCard)
- `/workflow/editor/[workflowId]` - Visual workflow editor (FlowEditor, Editor component with React Flow)
- `/workflow/runs/[workflowId]` - Execution history list (ExecutionsTable)
- `/workflow/runs/[workflowId]/[executionId]` - Detailed execution view (ExecutionViewer, PhaseStatusBadge)
- `/credentials` - Credential management (CreateCredentialDialog, DeleteCredentialDialog)

**Frontend API Layer:**
- `lib/api/client.ts` - ApiClient class with methods for all backend endpoints
- `lib/api/provider.tsx` - React context provider wrapping ApiClient with Clerk auth
- `lib/api/server.ts` - Server-side API client for Next.js server actions
- `app/api/workflows/execute/route.ts` - Next.js API route for workflow execution
- `app/api/executions/[executionId]/status/route.ts` - Next.js API route for execution status
- `app/api/executions/[executionId]/phases/route.ts` - Next.js API route for execution phases
- `app/api/executions/[executionId]/stop/route.ts` - Next.js API route to stop execution
- `app/api/workflows/cron/route.ts` - Next.js API route for cron job triggers

**Frontend Actions (Server Actions):**
- `actions/workflows/createWorkflow.ts` - Create workflow
- `actions/workflows/updateWorkFlow.ts` - Update workflow
- `actions/workflows/deleteWorkflow.ts` - Delete workflow
- `actions/workflows/duplicateWorkflow.ts` - Duplicate workflow
- `actions/workflows/publishWorkflow.ts` - Publish/unpublish workflow
- `actions/workflows/getWorkflow.ts` - Get workflow
- `actions/workflows/getWorkflowsForUser.ts` - Get user workflows
- `actions/workflows/executionQueries.ts` - Execution queries
- `actions/runWorkflow.ts` - Execute workflow
- `actions/credentials.ts` - Credential management
- `actions/analytics.ts` - Analytics queries

**Key Frontend Components:**
- FlowEditor - React Flow-based visual editor for workflows
- NodeComponent - Individual workflow task nodes
- TaskMenu - Task selection menu
- Topbar (SaveButton, ExecuteButton, PublishButton) - Editor controls
- ExecutionViewer - Real-time execution monitoring
- UserWorkflows - Workflow list with cards

### 2. Backend API Layer (FastAPI/Python)

**Main Application:**
- `app/main.py` - FastAPI app with CORS middleware, lifespan management, router registration

**Authentication:**
- `app/auth.py` - JWT token validation, get_current_user_id dependency
- `app/middleware/auth.py` - Authentication middleware

**API Routers (all prefixed with `/api`):**

**Workflows Router (`/api/workflows`):**
- `POST /` - Create workflow (requires auth, uses WorkflowService)
- `GET /` - Get user workflows (paginated, requires auth)
- `GET /{workflow_id}` - Get specific workflow
- `PUT /{workflow_id}` - Update workflow
- `DELETE /{workflow_id}` - Delete workflow
- `POST /{workflow_id}/execute` - Execute workflow immediately (queues to Redis)
- `POST /{workflow_id}/duplicate` - Duplicate workflow
- `POST /{workflow_id}/publish` - Publish workflow (sets status to PUBLISHED)

**Executions Router (`/api/executions`):**
- `GET /execute?workflowId={id}` - Execute workflow by ID (API secret auth)
- `GET /{execution_id}/status` - Get execution status with Redis job info
- `GET /{execution_id}/progress` - Get execution progress with phases
- `GET /{execution_id}` - Get execution details
- `GET /{execution_id}/phases` - Get execution with all phases
- `GET /{execution_id}/logs` - Get execution logs (via phase join)
- `GET /phases/{phase_id}` - Get specific phase details
- `POST /{execution_id}/stop` - Stop running execution
- `POST /{execution_id}/cancel` - Cancel execution (Redis job cancellation)
- `GET /workflow/{workflow_id}` - Get executions for a workflow
- `POST /workflow/{workflow_id}/execute-async` - Execute workflow asynchronously (Redis queue)
- `GET /queue/stats` - Get Redis job queue statistics

**Credentials Router (`/api/credentials`):**
- `POST /` - Create credential (requires auth, uses CredentialService)
- `GET /` - Get user credentials (requires auth)
- `DELETE /{credential_id}` - Delete credential

**Analytics Router (`/api/analytics`):**
- `GET /periods` - Get available time periods
- `GET /stats?period={period}` - Get workflow execution statistics
- `GET /execution-stats?period={period}` - Get execution statistics over time

**Monitoring Router (`/api/monitoring`):**
- `GET /health` - System health status
- `GET /workers` - Worker status and health
- `GET /queues` - Queue metrics and status
- `GET /metrics?hours={hours}` - System performance metrics
- `GET /errors?hours={hours}` - Error summary and trends
- `POST /metrics` - Record custom metric
- `GET /dashboard` - Comprehensive monitoring dashboard data

**Service Layer:**
- `services/workflow_service.py` - Workflow CRUD operations
- `services/execution_service.py` - Execution management, Redis job queuing
- `services/credential_service.py` - Credential management
- `services/analytics_service.py` - Analytics aggregation
- `services/monitoring_service.py` - System monitoring and metrics
- `services/redis_service.py` - Redis job queue management
- `services/auth_service.py` - Authentication and API secret validation
- `services/error_handling.py` - Error classification and retry logic

### 3. Execution Engine

**Workflow Executor:**
- `executor/workflow_executor.py` - Main workflow execution engine
  - WorkflowEnvironment class - Manages browser, page, playwright resources
  - Executes workflow phases sequentially
  - Error handling with retry logic and circuit breakers
  - Resource cleanup on completion/failure

**Task Executors (in `executor/executors/`):**
- `base_executor.py` - Base executor class
- `launch_browser_executor.py` - Launch browser instance
- `navigate_url_executor.py` - Navigate to URL
- `click_element_executor.py` - Click element
- `fill_input_executor.py` - Fill input field
- `extract_text_executor.py` - Extract text from element
- `wait_element_executor.py` - Wait for element
- `page_to_html_executor.py` - Convert page to HTML

**Task Registry:**
- `executor/task_registry.py` - Maps task types to executor classes

**Job Processing:**
- `job_queue.py` - Job priority definitions (LOW, NORMAL, HIGH, URGENT)
- `task_processor.py` - Background task processor (consumes from Redis)
- `services/redis_service.py` - Redis job queue operations (enqueue, dequeue, cancel)

### 4. Data Layer

**Database (PostgreSQL):**
- Models in `models.py`:
  - Workflow - Workflow definitions
  - WorkflowExecution - Execution records
  - ExecutionPhase - Individual phase execution records
  - ExecutionLog - Log entries for phases
  - Credential - User credentials (encrypted)

**Database Connection:**
- `database.py` - SQLAlchemy engine and session management
- `get_db` dependency for FastAPI route injection

**Schemas:**
- `schemas.py` - Pydantic models for request/response validation

### 5. Infrastructure Layer

**Redis:**
- Job queue for async workflow execution
- Worker health monitoring
- Queue statistics
- Job cancellation support

**External Services:**
- Clerk - Authentication provider
- Playwright - Browser automation

## Data Flow Diagrams

### Workflow Execution Flow:
1. User clicks "Execute" in frontend
2. Frontend calls `POST /app/api/workflows/execute` (Next.js route)
3. Next.js route calls `apiClient.executeWorkflowAsync()`
4. Backend receives `POST /api/executions/workflow/{id}/execute-async`
5. ExecutionService creates WorkflowExecution record in DB
6. ExecutionService enqueues job to Redis with execution_id as job_id
7. Task processor (background worker) picks up job from Redis
8. Task processor calls WorkflowExecutor.execute()
9. WorkflowExecutor runs phases sequentially using task executors
10. Each phase updates ExecutionPhase and ExecutionLog in DB
11. Frontend polls `GET /api/executions/{id}/status` for updates
12. On completion, execution status updated in DB

### Workflow Creation Flow:
1. User creates workflow in editor (FlowEditor component)
2. User clicks "Save" → calls `updateWorkflow` action
3. Action calls `apiClient.updateWorkflow(workflowId, { definition })`
4. Backend receives `PUT /api/workflows/{workflow_id}`
5. WorkflowService updates workflow in database
6. Frontend revalidates cache

### Authentication Flow:
1. User authenticates via Clerk
2. Clerk provides JWT token
3. Frontend stores token, includes in Authorization header
4. Backend `get_current_user_id` dependency extracts user_id from JWT
5. All protected routes use this dependency

## Component Relationships

**Frontend → Backend:**
- ApiClient makes HTTP requests to FastAPI endpoints
- Next.js API routes act as proxy/validation layer
- Server actions use server-side API client

**Backend → Database:**
- SQLAlchemy ORM for all database operations
- Service layer abstracts database access

**Backend → Redis:**
- RedisService handles all Redis operations
- Job queue for async execution
- Worker monitoring and health checks

**Execution Engine:**
- WorkflowExecutor orchestrates task execution
- Task executors perform specific browser automation tasks
- Error handling and retry logic throughout

## Key Features to Highlight

1. **Async Job Processing**: Redis-based job queue for workflow execution
2. **Real-time Monitoring**: Execution status polling, phase tracking
3. **Visual Workflow Editor**: React Flow-based drag-and-drop editor
4. **Error Handling**: Comprehensive error classification and retry mechanisms
5. **Resource Management**: Automatic cleanup of browser resources
6. **Authentication**: JWT-based auth with Clerk integration
7. **Monitoring**: System health, worker status, queue metrics
8. **Analytics**: Execution statistics and trends

## Diagram Structure Suggestions

1. **Top Layer**: Frontend components and pages
2. **Middle Layer**: API routes and client layer
3. **Backend Layer**: FastAPI routers and services
4. **Execution Layer**: Workflow executor and task executors
5. **Data Layer**: Database and Redis
6. **External Services**: Clerk, Playwright

Use arrows to show:
- HTTP requests (frontend → backend)
- Database queries (backend → database)
- Redis operations (backend → redis)
- Execution flow (executor → task executors)
- Authentication flow (Clerk → frontend → backend)

Include labels showing:
- HTTP methods (GET, POST, PUT, DELETE)
- Endpoint paths
- Data flow direction
- Component responsibilities

