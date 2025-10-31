"use client";
import { getWorkflowExecutions } from "@/actions/workflows";
import { useQuery } from "@tanstack/react-query";
import React from "react";
import {
  Table,
  TableBody,
  TableCaption,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { datesToDurationString } from "@/lib/helper";
import { Badge } from "@/components/ui/badge";
import ExecutionStatusIndicator from "./ExecutionStatusIndicator";
import { WorkflowExecutionStatus } from "@/lib/types";
import { Coins, CoinsIcon, Loader2Icon } from "lucide-react";
import { formatDistanceToNow } from "date-fns";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";

type InitialData = Awaited<ReturnType<typeof getWorkflowExecutions>>;

function ExecutionsTable({
  workflowId,
  initialData,
}: {
  workflowId: string;
  initialData: InitialData;
}) {
  const [page, setPage] = React.useState(1);
  const pageSize = 10;
  const [hasNextPage, setHasNextPage] = React.useState(true);
  const [pagingDir, setPagingDir] = React.useState<"next" | "prev" | null>(null);

  const query = useQuery({
    queryKey: ["executions", workflowId, page, pageSize],
    initialData: page === 1 ? initialData : undefined,
    placeholderData: (prev) => prev,
    queryFn: () => getWorkflowExecutions(workflowId, (page - 1) * pageSize, pageSize),
    refetchOnWindowFocus: false,
    refetchInterval: (q) => {
      const data = q.state.data as any[] | undefined;
      if (typeof document !== "undefined" && document.hidden) return false;
      const anyRunning = data?.some((e) => e.status === WorkflowExecutionStatus.RUNNING);
      return anyRunning ? 4000 : false;
    },
  });
  
  // Derive next page availability without extra probe request
  React.useEffect(() => {
    setHasNextPage(Array.isArray(query.data) && query.data.length === pageSize);
  }, [query.data, pageSize]);

  // Clear button-specific loading once fetch settles
  React.useEffect(() => {
    if (!query.isFetching && pagingDir) {
      setPagingDir(null);
    }
  }, [query.isFetching, pagingDir]);

  const router = useRouter();

  return (
    <div className="border rounded-lg shadow-md overflow-auto ">
      <Table className="h-full">
        <TableHeader className="bg-muted">
          <TableRow>
            <TableHead>Id</TableHead>
            <TableHead>Status</TableHead>
            <TableHead className="text-right text-sm text-muted-foreground">
              Started at
            </TableHead>
          </TableRow>
        </TableHeader>
        <TableBody className="gap-2 h-full overflow-auto">
          {(query.data || []).map((execution) => {
            const endTime = (execution.status === WorkflowExecutionStatus.RUNNING)
              ? new Date()
              : execution.completed_at;
            const duration = datesToDurationString(
              endTime,
              execution.started_at
            );

            const formattedStartedAt =
              execution.started_at &&
              formatDistanceToNow(new Date(execution.started_at), { addSuffix: true });

            return (
              <TableRow
                key={execution.id}
                className="cursor-pointer"
                onClick={() => {
                  router.push(`/workflow/runs/${execution.workflow_id}/${execution.id}`);
                }}
              >
                <TableCell>
                  <div className="flex flex-col">
                    <span className="font-semibold">{execution.id}</span>
                    <div className="text-muted-foreground text-xs flex gap-1 items-center">
                      <span className="">Triggered via</span>
                      <Badge variant={"outline"}>{execution.trigger}</Badge>
                    </div>
                  </div>
                </TableCell>
                <TableCell>
                  <div className="flex flex-col">
                    <div className="flex gap-2 items-center">
                      <ExecutionStatusIndicator
                        status={execution.status as WorkflowExecutionStatus}
                      />  
                      <span className="font-semibold capitalize">
                        {execution.status}
                      </span>
                    </div>
                    <div className="text-muted-foreground text-xs mx-5">
                      {duration}
                    </div>
                  </div>
                </TableCell>
                <TableCell className="text-right text-muted-foreground capitalize first:uppercase">
                  {formattedStartedAt}
                </TableCell>
              </TableRow>
            );
          })}
        </TableBody>
      </Table>
      <div className="flex items-center justify-between px-3 py-2 border-t bg-muted/30">
        <div className="text-xs text-muted-foreground">Page {page}</div>
        <div className="flex gap-2">
          <Button
            variant="outline"
            size="sm"
            disabled={page === 1 || (pagingDir === "prev" && query.isFetching)}
            onClick={() => {
              setPagingDir("prev");
              setPage((p) => Math.max(1, p - 1));
            }}
          >
            {pagingDir === "prev" && query.isFetching ? (
              <span className="inline-flex items-center gap-1">
                <Loader2Icon className="h-3 w-3 animate-spin" />
                Prev
              </span>
            ) : (
              "Prev"
            )}
          </Button>
          <Button
            variant="outline"
            size="sm"
            disabled={!hasNextPage || (pagingDir === "next" && query.isFetching)}
            onClick={() => {
              setPagingDir("next");
              setPage((p) => p + 1);
            }}
          >
            {pagingDir === "next" && query.isFetching ? (
              <span className="inline-flex items-center gap-1">
                <Loader2Icon className="h-3 w-3 animate-spin" />
                Next
              </span>
            ) : (
              "Next"
            )}
          </Button>
        </div>
      </div>
    </div>
  );
}

export default ExecutionsTable;
