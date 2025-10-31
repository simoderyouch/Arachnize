import { getWorkflowExecutionWithPhases } from "@/actions/workflows";
import Topbar from "@/app/workflow/_components/topbar/Topbar";
import { Loader2Icon } from "lucide-react";
import { Suspense } from "react";
import ExecutionViewer from "./_components/ExecutionViewer";

function ExecutionViewerPage({
  params,
}: {
  params: Promise<{ executionId: string; workflowId: string }>;
}) {
  return (
    <div className="flex flex-col h-screen w-full overflow-hidden">
      <Suspense fallback={<div>Loading...</div>}>
        <ExecutionViewerContent params={params} />
      </Suspense>
    </div>
  );
}

async function ExecutionViewerContent({
  params,
}: {
  params: Promise<{ executionId: string; workflowId: string }>;
}) {
  const { executionId, workflowId } = await params;
  
  return (
    <>
      <Topbar
        workflowId={workflowId}
        title="Workflow run details"
        subtitle={`Execution Id: ${executionId}`}
        hideButtons
      />
      <section className="flex h-full overflow-auto">
        <Suspense
          fallback={
            <div className="flex w-full items-center justify-center">
              <Loader2Icon className="h-10 w-10 animate-spin stroke-primary" />
            </div>
          }
        >
          <ExecutionViewerWrapper executionId={executionId} />
        </Suspense>
      </section>
    </>
  );
}

export default ExecutionViewerPage;

async function ExecutionViewerWrapper({
  executionId,
}: {
  executionId: string;
}) {
  // Validate execution ID
  if (!executionId || executionId === 'undefined' || executionId === 'null') {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-center">
          <h2 className="text-xl font-semibold text-red-600">Invalid Execution ID</h2>
          <p className="text-muted-foreground mt-2">
            The execution ID "{executionId}" is not valid.
          </p>
        </div>
      </div>
    );
  }

  try {
    const workflowExecution = await getWorkflowExecutionWithPhases(executionId);

    if (!workflowExecution) {
      return (
        <div className="flex items-center justify-center h-full">
          <div className="text-center">
            <h2 className="text-xl font-semibold">Execution Not Found</h2>
            <p className="text-muted-foreground mt-2">
              The execution with ID "{executionId}" could not be found.
            </p>
          </div>
        </div>
      );
    }

    console.log("🔍 ExecutionViewerWrapper - workflowExecution:", workflowExecution);
    console.log("🔍 ExecutionViewerWrapper - workflowExecution.id:", workflowExecution?.id);
    return <ExecutionViewer initialData={workflowExecution} />;
  } catch (error: any) {
    return (
      <div className="flex items-center justify-center h-full">
        <div className="text-center">
          <h2 className="text-xl font-semibold text-red-600">Error Loading Execution</h2>
          <p className="text-muted-foreground mt-2">
            {error.message || "Failed to load execution details"}
          </p>
        </div>
      </div>
    );
  }
}
