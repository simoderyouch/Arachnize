"use client";

import {
  getWorkflowExecutionWithPhases,
  getWorkflowPhaseDetails,
  getExecutionLogs,
} from "@/actions/workflows";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Separator } from "@/components/ui/separator";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { datesToDurationString } from "@/lib/helper";
import {
  ExecutionPhaseStatus,
  LogLevel,
  WorkflowExecutionStatus,
} from "@/lib/types";
import { useQuery } from "@tanstack/react-query";
import { formatDistanceToNow } from "date-fns";
import {
  CalendarIcon,
  CircleDashedIcon,
  ClockIcon,
  CoinsIcon,
  Loader2Icon,
  LucideIcon,
  WorkflowIcon,
  WifiIcon,
  WifiOffIcon,
} from "lucide-react";

import { Input } from "@/components/ui/input";
import { cn } from "@/lib/utils";
import { ExecutionLog } from "@/lib/types";
import React, { useEffect, useState } from "react";
import PhaseStatusBadge from "./PhaseStatusBadge";
import ReactCountUpWrapper from "@/components/ReactCountUpWrapper";
import { toast } from "sonner";

type ExecutionData = Awaited<ReturnType<typeof getWorkflowExecutionWithPhases>>;

function ExecutionViewer({ initialData }: { initialData: ExecutionData }) {
  const [selectedPhase, setSelectedPhase] = useState<string | null>(null);
  const [realTimeLogs, setRealTimeLogs] = useState<ExecutionLog[]>([]);
  const [lastUpdate, setLastUpdate] = useState<Date>(new Date());
  const [tick, setTick] = useState<number>(0);

  const query = useQuery({
    queryKey: ["execution", initialData?.id, lastUpdate],
    queryFn: () => getWorkflowExecutionWithPhases(initialData!.id),
    refetchInterval: (q) => {
      return q.state.data?.status === WorkflowExecutionStatus.RUNNING ? 1000 : false;
    },
    enabled: !!initialData?.id && initialData.id !== 'undefined',
  });

  const phaseDetails = useQuery({
    queryKey: ["phaseDetails", selectedPhase, query.data?.status],
    enabled: Boolean(selectedPhase && selectedPhase !== 'undefined' && selectedPhase.trim() !== ''),
    queryFn: () => {
      if (!selectedPhase || selectedPhase === 'undefined' || selectedPhase.trim() === '') {
        throw new Error('No valid phase selected');
      }
      return getWorkflowPhaseDetails(selectedPhase);
    },
  });

  const isRunning = query.data?.status === WorkflowExecutionStatus.RUNNING;


  const logsQuery = useQuery({
    queryKey: ["executionLogs", initialData?.id],
    enabled: !!initialData?.id,
    queryFn: () => getExecutionLogs(initialData!.id),
    refetchInterval: () => (isRunning ? 4000 : false),
  });

  useEffect(() => {
    if (!isRunning) return;
    const interval = setInterval(() => setTick((t) => t + 1), 1000);
    return () => clearInterval(interval);
  }, [isRunning]);

  useEffect(() => {
    const phases = query.data?.phases || [];
    if (phases.length === 0) return;

    if (isRunning) {
      const runningPhases = phases.filter((phase: any) => phase.status === ExecutionPhaseStatus.RUNNING);
      if (runningPhases.length > 0) {
        setSelectedPhase(runningPhases[0]?.id || null);
        return;
      }
      
      const phaseToSelect = [...phases]
        .filter((phase: any) => phase.startedAt)
        .sort((a: any, b: any) => new Date(b.startedAt).getTime() - new Date(a.startedAt).getTime())[0];
      
      setSelectedPhase(phaseToSelect?.id || null);
    } else {
      const phaseToSelect = [...phases]
        .filter((phase: any) => phase.completedAt)
        .sort((a: any, b: any) => new Date(b.completedAt).getTime() - new Date(a.completedAt).getTime())[0];
      
      setSelectedPhase(phaseToSelect?.id || phases[0]?.id || null);
    }
  }, [query.data?.phases, isRunning]);

  const startAtDate = (query.data?.startedAt || query.data?.started_at) 
    ? new Date(query.data.startedAt || query.data.started_at) 
    : null;
  const endAtDate = isRunning
    ? new Date()
    : (query.data?.completedAt || query.data?.completed_at)
      ? new Date(query.data.completedAt || query.data.completed_at)
      : null;
  
  const duration = startAtDate ? datesToDurationString(endAtDate, startAtDate) : null;




  return (
    <div className="flex w-full h-full">
      <aside className="w-[440px] min-w-[440px] max-w-[440px] border-r-2 border-separate flex flex-grow flex-col overflow-hidden">
        <div className="py-4 px-2">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-2">
              <h3 className="text-lg font-semibold">Execution Details</h3>
            </div>
          </div>
          
          <ExecutionLabel
            icon={CircleDashedIcon}
            label="Status"
            value={
              <div className="font-semibold capitalize flex gap-2 items-center">
                <PhaseStatusBadge
                  status={query.data?.status as ExecutionPhaseStatus}
                />
                <span className="">{query.data?.status}</span>
              </div>
            }
          />
          {/* Real-time connection status removed per request */}
          <ExecutionLabel
            icon={CalendarIcon}
            label="Started At"
            value={
              <span className="lowercase">
                {(query.data?.startedAt || query.data?.started_at)
                  ? formatDistanceToNow(new Date(query.data.startedAt || query.data.started_at), {
                      addSuffix: true,
                    })
                  : "-"}
              </span>
            }
          />
          <ExecutionLabel
            icon={ClockIcon}
            label="Duration"
            value={
              duration ? (
                duration
              ) : (query.data?.startedAt || query.data?.started_at) ? (
                <Loader2Icon className="animate-spin" size={20} />
              ) : (
                "-"
              )
            }
          />
      
    
        </div>
        <Separator />
        <div className="flex items-center justify-center py-2 px-4">
          <div className="text-muted-foreground flex items-center gap-2">
            <WorkflowIcon size={20} className="stroke-muted-foreground/80" />
            <span className="font-semibold">Phases</span>
          </div>
        </div>
        <Separator />
        <div className="overflow-auto h-full px-2 py-4">
          {query.data?.phases.map((phase: any, index: number) => (
            <Button
              key={phase.id}
              className="w-full justify-between"
              variant={selectedPhase === phase.id ? "secondary" : "ghost"}
              onClick={() => {
                if (isRunning) return;
                setSelectedPhase(phase.id);
              }}
            >
              <div className="flex items-center gap-2">
                <Badge variant={"outline"}>{index + 1}</Badge>
                <p className="font-semibold">{phase.name}</p>
              </div>
              <PhaseStatusBadge status={phase.status as ExecutionPhaseStatus} />
            </Button>
          ))}
        </div>
      </aside>
      <div className="flex w-full h-full">
        {isRunning && (
          <div className="flex items-center flex-col gap-2 justify-center h-full w-full">
            <p className="font-bold">Run is in progress, please wait</p>
          </div>
        )}
        {!isRunning && !selectedPhase && (
          <div className="flex items-center flex-col gap-2 justify-center h-full w-full">
            <div className="flex flex-col gap-1 text-center">
              <p className="font-bold"> No phase selected</p>
              <p className="text-sm text-muted-foreground">
                Select a phase to view details
              </p>
            </div>
          </div>
        )}
        {!isRunning && selectedPhase && phaseDetails.data && (
          <div className="flex flex-col py-4 container gap-4 overflow-auto">
            <div className="flex gap-2 items-center">
              <Badge variant={"outline"} className="space-x-4">
                <div className="flex gap-1 items-center">
                  <ClockIcon size={18} className="text-muted-foreground" />
                  <span> Duration </span>
                </div>
                <span>
                  {(() => {
                    const pStart = phaseDetails.data.started_at
                      ? new Date(phaseDetails.data.started_at)
                      : null;
                    const pEnd = phaseDetails.data.completed_at
                      ? new Date(phaseDetails.data.completed_at)
                      : null;
                    return datesToDurationString(pEnd, pStart) || "-";
                  })()}
                </span>
              </Badge>
            </div>
            <ParameterViewer
              title="Inputs"
              subTitle="Inputs used for this phase"
              paramsJson={phaseDetails.data.inputs}
            />

            <ParameterViewer
              title="Outputs"
              subTitle="Outputs generated by this phase"
              paramsJson={phaseDetails.data.outputs}
            />

            <LogViewer 
              isLoading={logsQuery.isLoading || logsQuery.isFetching}
              logs={(logsQuery.data || []).filter((log: any) => 
                !selectedPhase || log.execution_phase_id === selectedPhase
              )} 
              realTimeLogs={realTimeLogs.filter(log => 
                log.execution_phase_id === selectedPhase || !log.execution_phase_id
              )} 
            />
          </div>
        )}
      </div>
    </div>
  );
}

export default ExecutionViewer;

function ExecutionLabel({
  icon,
  label,
  value,
}: {
  icon: LucideIcon;
  label: React.ReactNode;
  value: React.ReactNode;
}) {
  const Icon = icon;
  return (
    <div className="flex justify-between items-center py-2 px-4 text-sm">
      <div className="text-muted-foreground flex items-center gap-2">
        <Icon size={20} className="stroke-muted-foreground/20" />
        <span>{label}</span>
      </div>
      <div className="font-semibold flex gap-2 items-center capitalize">
        {value}
      </div>
    </div>
  );
}

function ParameterViewer({
  title,
  subTitle,
  paramsJson,
}: {
  title: string;
  subTitle: string;
  paramsJson: string | null;
}) {
  const params = paramsJson ? JSON.parse(paramsJson) : undefined;

  return (
    <Card>
      <CardHeader className="rounded-lg rounded-b-none border-b py-4 bg-gray-50 dark:bg-background">
        <CardTitle className="text-base">{title}</CardTitle>
        <CardDescription className="text-muted-foreground text-sm">
          {subTitle}
        </CardDescription>
      </CardHeader>
      <CardContent className="py-4">
        <div className="flex flex-col gap-2">
          {(!params || Object.keys(params).length === 0) && (
            <div className="text-sm">No parameters generated by this phase</div>
          )}
          {params &&
            Object.entries(params).map(([key, value]) => (
              <div
                key={key}
                className="flex justify-between items-center space-y-1"
              >
                <p className="text-sm text-muted-foreground flex-1 basis-1/3">
                  {key}
                </p>
                <Input
                  readOnly
                  className="flex basis-2/3"
                  value={value as string}
                />
              </div>
            ))}
        </div>
      </CardContent>
    </Card>
  );
}

function LogViewer({ 
  logs, 
  realTimeLogs,
  isLoading
}: { 
  logs: ExecutionLog[] | undefined;
  realTimeLogs?: ExecutionLog[];
  isLoading?: boolean;
}) {
  // Combine stored logs with real-time logs
  const allLogs = React.useMemo(() => {
    const storedLogs = logs || [];
    const rtLogs = realTimeLogs || [];
    
    // Merge and sort by timestamp
    const combined = [...storedLogs, ...rtLogs];
    return combined.sort((a, b) => 
      new Date(a.timestamp).getTime() - new Date(b.timestamp).getTime()
    );
  }, [logs, realTimeLogs]);
  console.log(allLogs);
  if (isLoading) {
    return (
      <Card className="w-full">
        <CardHeader className="rounded-lg rounded-b-none border-b py-4 bg-gray-50 dark:bg-background">
          <CardTitle className="text-base">Logs</CardTitle>
          <CardDescription className="text-muted-foreground text-sm">
            Loading logs from backend...
          </CardDescription>
        </CardHeader>
        <CardContent className="p-4">
          <div className="flex items-center justify-center gap-2 text-sm text-muted-foreground">
            <Loader2Icon className="h-4 w-4 animate-spin" /> Fetching logs
          </div>
        </CardContent>
      </Card>
    );
  }

  if (!allLogs || allLogs.length === 0) {
    return (
      <Card className="w-full">
        <CardHeader className="rounded-lg rounded-b-none border-b py-4 bg-gray-50 dark:bg-background">
          <CardTitle className="text-base">Logs</CardTitle>
          <CardDescription className="text-muted-foreground text-sm">
            Logs generated by this phase {realTimeLogs && realTimeLogs.length > 0 ? '(including real-time updates)' : ''}
          </CardDescription>
        </CardHeader>
        <CardContent className="p-4">
          <div className="text-sm text-muted-foreground text-center">
            No logs available yet...
            
          </div>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card className="w-full">
      <CardHeader className="rounded-lg rounded-b-none border-b py-4 bg-gray-50 dark:bg-background">
        <CardTitle className="text-base flex items-center gap-2">
          Logs
          {realTimeLogs && realTimeLogs.length > 0 && (
            <Badge variant="outline" className="text-xs">
              {realTimeLogs.length} live
            </Badge>
          )}
        </CardTitle>
        <CardDescription className="text-muted-foreground text-sm">
          Logs generated by this phase {realTimeLogs && realTimeLogs.length > 0 ? '(including real-time updates)' : ''}
        </CardDescription>
      </CardHeader>
      <CardContent className="p-0">
        <Table>
          <TableHeader className="text-muted-foreground text-sm">
            <TableRow>
              <TableHead>Time</TableHead>
              <TableHead>Level</TableHead>
              <TableHead>Message</TableHead>
              <TableHead style={{ width: 60 }}>Source</TableHead>
            </TableRow>
          </TableHeader>
          <TableBody>
            {allLogs.map((log, index) => {
              const isRealTime = realTimeLogs?.some(rtLog => rtLog.id === log.id);
              return (
                <TableRow 
                  key={`${log.id}-${index}`} 
                  className={cn(
                    "text-muted-foreground",
                    isRealTime && "bg-blue-50 border-l-2 border-l-blue-500"
                  )}
                >
                  <TableCell
                    width={190}
                    className="text-xs text-muted-foreground p-[2px] pl-4"
                  >
                    {new Date(log.timestamp).toLocaleString()}
                  </TableCell>
                  <TableCell
                    width={80}
                    className={cn(
                      "uppercase text-sm font-bold p-[3px] pl-4",
                      (log.log_level as LogLevel) === "ERROR" && "text-destructive",
                      (log.log_level as LogLevel) === "INFO" && "text-primary",
                      (log.log_level as LogLevel) === "WARNING" && "text-yellow-600"
                    )}
                  >
                    {log.log_level}
                  </TableCell>
                  <TableCell className="text-sm flex-1 p-[3px] pl-4">
                    {log.message}
                  </TableCell>
                  <TableCell className="text-xs p-[3px] pl-4">
                    {isRealTime ? (
                      <Badge variant="outline" className="text-xs bg-blue-100 text-blue-700">
                        Live
                      </Badge>
                    ) : (
                      <Badge variant="outline" className="text-xs">
                        Stored
                      </Badge>
                    )}
                  </TableCell>
                </TableRow>
              );
            })}
          </TableBody>
        </Table>
      </CardContent>
    </Card>
  );
}
