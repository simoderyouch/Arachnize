"use client";
import { runWorkflow } from "@/actions/runWorkflow";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import useExecutionPlan from "@/hooks/useExecutionPlan";
import { useMutationWrapper } from "@/hooks/useMutationWrapper";
import { useReactFlow } from "@xyflow/react";
import { ChevronDownIcon, PlayIcon, MonitorIcon, BugIcon } from "lucide-react";
import React from "react";
import { toast } from "sonner";
import { useRouter } from "next/navigation";

function ExecuteButton({ workflowId }: { workflowId: string }) {
  const generateExecutionPlan = useExecutionPlan();
  const router = useRouter();
  


  const mutation = useMutationWrapper(runWorkflow, {
    onSuccess: (res: any) => {
      const loadingId = `flow-execution-${workflowId}`;
      toast.dismiss(loadingId);
      const executionId = res?.executionId;
      if (executionId) {
        toast.success("Workflow queued", { id: loadingId });
        router.push(`/workflow/runs/${workflowId}/${executionId}`);
      } else {
        toast.success("Workflow queued", { id: loadingId });

      }
      
    },
    onError: (error: any) => {
      const loadingId = `flow-execution-${workflowId}`;
      toast.dismiss(loadingId);
      toast.error(error.message || "Something went wrong", { id: loadingId });
    },
  });

  const { toObject } = useReactFlow();

  const executeWithPriority = (priority: 'LOW' | 'NORMAL' | 'HIGH' | 'URGENT') => {
    const plan = generateExecutionPlan();
    if (!plan) return;
    
    toast.loading("Starting execution...", { 
      id: `flow-execution-${workflowId}`,
      duration: Infinity
    });
    
    mutation.mutate({
      workflowId,
      flowDefinition: JSON.stringify(toObject()),
      priority,
    });
  };


  return (
    <div className="flex items-center">
      <Button
        variant="outline"
        className="flex items-center gap-2 rounded-r-none border-r-0"
        disabled={mutation.isPending}
        onClick={() => executeWithPriority('NORMAL')}
      >
        <PlayIcon size={16} className="stroke-orange-400" /> 
        {mutation.isPending ? "Queuing..." : "Execute"}
      </Button>
      
      <DropdownMenu>
        <DropdownMenuTrigger asChild>
          <Button
            variant="outline"
            size="sm"
            className="rounded-l-none px-2"
            disabled={mutation.isPending}
          >
            <ChevronDownIcon size={14} />
          </Button>
        </DropdownMenuTrigger>
        <DropdownMenuContent align="end">
          
          <DropdownMenuLabel>Execution Priority</DropdownMenuLabel>
          <DropdownMenuItem onClick={() => executeWithPriority('LOW')}>
            <div className="flex flex-col">
              <span>Low Priority</span>
              <span className="text-xs text-gray-500">Background processing</span>
            </div>
          </DropdownMenuItem>
          <DropdownMenuItem onClick={() => executeWithPriority('NORMAL')}>
            <div className="flex flex-col">
              <span>Normal Priority</span>
              <span className="text-xs text-gray-500">Standard processing</span>
            </div>
          </DropdownMenuItem>
          <DropdownMenuItem onClick={() => executeWithPriority('HIGH')}>
            <div className="flex flex-col">
              <span>High Priority</span>
              <span className="text-xs text-gray-500">Faster processing</span>
            </div>
          </DropdownMenuItem>
          <DropdownMenuItem onClick={() => executeWithPriority('URGENT')}>
            <div className="flex flex-col">
              <span>Urgent Priority</span>
              <span className="text-xs text-gray-500">Immediate processing</span>
            </div>
          </DropdownMenuItem>
          

        </DropdownMenuContent>
      </DropdownMenu>
    </div>
  );
}

export default ExecuteButton;