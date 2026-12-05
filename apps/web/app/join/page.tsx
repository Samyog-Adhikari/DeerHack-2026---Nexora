"use client";

import * as React from "react";
import Link from "next/link";
import { ArrowLeft, Smartphone } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { BlurFade } from "@/components/magicui/blur-fade";
import { BorderBeam } from "@/components/magicui/border-beam";

export default function JoinPage() {
  const [consent, setConsent] = React.useState(false);
  const [zoneId, setZoneId] = React.useState("ENT");
  const [participantId, setParticipantId] = React.useState<string | null>(null);
  const [activeZone, setActiveZone] = React.useState<string>("—");
  const [sessionNote, setSessionNote] = React.useState<string>("");
  const [error, setError] = React.useState<string | null>(null);

  const handleJoin = async () => {
    setError(null);
    try {
      const res = await fetch("/api/v1/join", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          venue_id: "demo-venue",
          event_id: "demo-event",
          consent,
          zone_id: zoneId,
          mode: "manual",
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        setError(data.detail || "Join rejected");
        return;
      }
      setParticipantId(data.participant_id);
      setActiveZone(data.zone_id);
      setSessionNote(data.note || "");
    } catch {
      setError("Could not reach SAJAK API");
    }
  };

  const handleZoneChange = async (nextZone: string) => {
    setZoneId(nextZone);
    if (!participantId) return;
    try {
      const res = await fetch(`/api/v1/join/${encodeURIComponent(participantId)}/heartbeat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ zone_id: nextZone, mode: "manual" }),
      });
      if (res.ok) {
        const data = await res.json();
        setActiveZone(data.zone_id);
      }
    } catch {
      setError("Could not update zone");
    }
  };

  const handleLeave = async () => {
    if (!participantId) return;
    try {
      await fetch(`/api/v1/join/${encodeURIComponent(participantId)}`, { method: "DELETE" });
    } finally {
      setParticipantId(null);
      setActiveZone("—");
      setSessionNote("");
    }
  };

  return (
    <main className="mx-auto flex min-h-screen max-w-md items-center px-4 py-8">
      <BlurFade className="w-full">
        <Card className="w-full overflow-hidden">
          {participantId && <BorderBeam size={180} duration={7} colorFrom="#34d399" colorTo="#38bdf8" />}
          <CardHeader className="border-b border-border/60 pb-3">
            <div>
              <p className="text-[10px] font-bold uppercase tracking-[0.14em] text-muted-foreground">
                Anonymous Session
              </p>
              <CardTitle className="mt-0.5 flex items-center gap-2 text-lg">
                <Smartphone className="h-4 w-4 text-sky-400" />
                SAJAK Venue Join
              </CardTitle>
            </div>
            <Badge variant="default">SIMULATED</Badge>
          </CardHeader>
          <CardContent className="space-y-4 pt-4">
            <p className="text-xs leading-relaxed text-muted-foreground">
              This demo creates a short-lived anonymous identifier and shows your selected zone as{" "}
              <strong className="text-foreground">SIMULATED</strong> on the radar. It does not
              request GPS, device motion, or personal identity.
            </p>

            <label className="flex cursor-pointer items-start gap-2.5 rounded-lg border border-border bg-background/60 p-3 text-xs leading-relaxed">
              <input
                type="checkbox"
                checked={consent}
                onChange={(e) => setConsent(e.target.checked)}
                className="mt-0.5 h-4 w-4 accent-sky-400"
              />
              <span>
                I explicitly consent to share a manual zone selection as an anonymous, short-lived
                session for this demo.
              </span>
            </label>

            <label className="block space-y-1.5 text-xs">
              <span className="text-muted-foreground">Select your current zone (manual)</span>
              <select
                value={zoneId}
                onChange={(e) => handleZoneChange(e.target.value)}
                className="h-9 w-full rounded-md border border-input bg-background px-3 text-xs text-foreground"
              >
                <option value="ENT">ENT · Entrance / Registration</option>
                <option value="HALL">HALL · Main Hall</option>
                <option value="EXIT_A">EXIT_A · Exit A</option>
                <option value="EXIT_B">EXIT_B · Exit B</option>
              </select>
            </label>

            <div className="flex gap-2">
              <Button type="button" className="flex-1" onClick={handleJoin}>
                {participantId ? "Update zone" : "Join session"}
              </Button>
              {participantId && (
                <Button type="button" variant="outline" onClick={handleLeave}>
                  Leave
                </Button>
              )}
            </div>

            {error && (
              <div className="rounded-lg border border-red-500/40 bg-red-500/10 px-3 py-2 text-xs text-red-200">
                {error}
              </div>
            )}

            {participantId && (
              <div className="space-y-1.5 rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-3 text-xs">
                <div>
                  <strong>Session ID:</strong> <code>{participantId}</code>
                </div>
                <div className="flex items-center gap-2">
                  <strong>Zone:</strong> <span>{activeZone}</span>
                  <Badge variant="default">SIMULATED</Badge>
                </div>
                {sessionNote && <p className="text-[11px] text-muted-foreground">{sessionNote}</p>}
              </div>
            )}

            <Link
              href="/"
              className="inline-flex items-center gap-1.5 text-xs text-sky-400 hover:underline"
            >
              <ArrowLeft className="h-3.5 w-3.5" /> Back to operator dashboard
            </Link>
          </CardContent>
        </Card>
      </BlurFade>
    </main>
  );
}
