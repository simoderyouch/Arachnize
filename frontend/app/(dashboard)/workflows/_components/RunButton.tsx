"use client";

import { runWorkflow } from "@/actions/runWorkflow";
import { Button } from "@/components/ui/button";
import { useMutationWrapper } from "@/hooks/useMutationWrapper";
import { useRouter } from "next/navigation";
import { PlayIcon } from "lucide-react";
import { toast } from "sonner";

function RunButton({ workflowId }: { workflowId: string }) {
  const router = useRouter();
  const mutation = useMutationWrapper(runWorkflow, {
    onSuccess: (res: any) => {
      const executionId = res?.executionId;
      if (executionId) {
        toast.success("Starting execution...", { id: workflowId });
        router.push(`/workflow/runs/${workflowId}/${executionId}`);
      } else {
        toast.success("Workflow queued", { id: workflowId });
      }
    },
    onError: (error: any) => {
      toast.error(error.message || "Something went wrong", { id: workflowId });
    },
  });

  return (
    <Button
      variant={"outline"}
      size={"sm"}
      className="flex items-center gap-2"
      onClick={() => {
        toast.success("Worflow run...", { id: workflowId });
        mutation.mutate({
          workflowId,
        });
      }}
    >
      <PlayIcon size={16} />
      Run
    </Button>
  );
}

export default RunButton;
