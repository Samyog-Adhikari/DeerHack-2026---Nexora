import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const badgeVariants = cva(
  "inline-flex items-center gap-1.5 rounded-md border px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider whitespace-nowrap transition-colors",
  {
    variants: {
      variant: {
        default: "border-sky-500/30 bg-sky-500/10 text-sky-300",
        secondary: "border-border bg-secondary text-muted-foreground",
        amber: "border-amber-500/35 bg-amber-500/15 text-amber-300",
        emerald: "border-emerald-500/35 bg-emerald-500/15 text-emerald-300",
        violet: "border-violet-500/35 bg-violet-500/15 text-violet-300",
      },
    },
    defaultVariants: {
      variant: "default",
    },
  }
);

export interface BadgeProps
  extends React.HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {}

export function Badge({ className, variant, ...props }: BadgeProps) {
  return <span className={cn(badgeVariants({ variant }), className)} {...props} />;
}
