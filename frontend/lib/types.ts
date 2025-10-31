import { Node } from "@xyflow/react";
import { LucideProps } from "lucide-react";
import React from "react";

// Generic browser types (no specific library dependency)
export interface Browser {
  // Generic browser interface
}

export interface Page {
  // Generic page interface
}

// Add workflow and execution types to replace Prisma types
export interface Workflow {
  id: string;
  name: string;
  description?: string | null;
  definition: string;
  execution_plan?: string | null;
  user_id: string;
  status: string;
  cron?: string | null;
  created_at: Date | string;
  updated_at: Date | string;
  last_run_at?: Date | string | null;
  last_run_status?: string | null;
  last_run_id?: string | null;
  next_run_at?: Date | string | null;
}

export interface WorkflowExecution {
  id: string;
  workflow_id: string;
  user_id: string;
  status: WorkflowExecutionStatus;
  trigger: WorkflowExecutionTrigger;
  definition: string;
  started_at?: string;
  completed_at?: string;
  created_at: string;
  updated_at: string;
  phases?: ExecutionPhase[];
}

export interface ExecutionPhase {
  id: string;
  workflow_execution_id: string;
  user_id: string;
  status: ExecutionPhaseStatus;
  number: number;
  node: string;
  name: string;
  started_at?: string;
  completed_at?: string;
  inputs?: string;
  outputs?: string;
  created_at: string;
  updated_at: string;
}

export interface ExecutionLog {
  id: string;
  workflow_execution_id: string;
  execution_phase_id?: string;
  user_id: string;
  log_level: "INFO" | "ERROR" | "DEBUG" | "WARNING";
  message: string;
  timestamp: string;
}

export enum WorkflowStatus {
  DRAFT = "DRAFT",
  PUBLISHED = "PUBLISHED",
}

export enum TaskType {
  LAUNCH_BROWSER = "LAUNCH_BROWSER",
  PAGE_TO_HTML = "PAGE_TO_HTML",
  EXTRACT_TEXT_FROM_ELEMENT = "EXTRACT_TEXT_FROM_ELEMENT",
  FILL_INPUT = "FILL_INPUT",
  CLICK_ELEMENT = "CLICK_ELEMENT",
  WAIT_FOR_ELEMENT = "WAIT_FOR_ELEMENT",
  DELIVER_VIA_WEBHOOK = "DELIVER_VIA_WEBHOOK",
  EXTRACT_DATA_WITH_AI = "EXTRACT_DATA_WITH_AI",
  READ_PROPERTY_FROM_JSON = "READ_PROPERTY_FROM_JSON",
  ADD_PROPERTY_TO_JSON = "ADD_PROPERTY_TO_JSON",
  NAVIGATE_URL = "NAVIGATE_URL",
  SCROLL_TO_ELEMENT = "SCROLL_TO_ELEMENT",
}
export enum TaskParamType {
  STRING = "STRING",
  BROWSE_INSTANCE = "BROWSE_INSTANCE",
  SELECT = "SELECT",
  CREDENTIAL = "CREDENTIAL",
}

export enum FlowToExecutionPlanValidationError {
  "NO_ENTRY",
  "INVALID_INPUTS",
}
export enum WorkflowExecutionStatus {
  PENDING = "PENDING",
  RUNNING = "RUNNING",
  COMPLETED = "COMPLETED",
  FAILED = "FAILED",
}

export enum ExecutionPhaseStatus {
  PENDING = "PENDING",
  RUNNING = "RUNNING",
  COMPLETED = "COMPLETED",
  FAILED = "FAILED",
  CREATED = "CREATED",
}

export enum WorkflowExecutionTrigger {
  MANUAl = "MANUAL",
  CRON = "CRON",
}

export interface AppNodeData {
  [key: string]: any;
  type: TaskType;
  inputs: Record<string, string>;
}

export interface AppNode extends Node {
  data: AppNodeData;
}

export interface TaskParam {
  name: string;
  type: TaskParamType;
  helperText?: string;
  required?: boolean;
  hideHandle?: boolean;
  [key: string]: any;
}

export interface ParamProps {
  param: TaskParam;
  value: string;
  updateNodeParamValue: (newValue: string) => void;
  disabled?: boolean;
}

export type WorkflowTask = {
  label: string;
  icon: React.FC<LucideProps>;
  type: TaskType;
  isEntryPoint?: boolean;
  inputs: TaskParam[];
  outputs: TaskParam[];
};

export type WorkflowExecutionPlanPhase = {
  phase: number;
  nodes: AppNode[];
};
export type WorkflowExecutionPlan = WorkflowExecutionPlanPhase[];

export type AppNodeMissingInputs = {
  nodeId: string;
  inputs: string[];
};

export type Enviornment = {
  browser?: Browser;
  page?: Page;
  phases: {
    [key: string]: {
      inputs: Record<string, string>;
      outputs: Record<string, string>;
    };
  };
};

export const LogLevels = ["INFO", "ERROR", "DEBUG", "WARNING"] as const;
export type LogLevel = (typeof LogLevels)[number];

export type Log = { message: string; level: LogLevel; timeStamp: Date };

export type LogFunction = (message: string) => void;

export type LogCollector = {
  getAll(): Log[];
} & {
  [key in LogLevel]: LogFunction;
};

export type ExecutionEnviornment<T extends WorkflowTask> = {
  getInput(name: T["inputs"][number]["name"]): string;
  setOutput(name: T["outputs"][number]["name"], value: string): void;
  getBrowser(): Browser | undefined;
  setBrowser(browser: Browser): void;
  setPage(page: Page): void;
  getPage(): Page | undefined;
  log: LogCollector;
};

export type Period = {
  year: number;
  month: number;
};

export type WorkflowExecutionType = Record<
  string,
  {
    success: number;
    failed: number;
  }
>;