"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Plus, CheckCircle2, CalendarClock, FileText, Sparkles } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { apiFetch } from "@/lib/api";
import type { CalendarEvent, Note, Task } from "@/types/workspace";

export default function DashboardPage() {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [notes, setNotes] = useState<Note[]>([]);
  const [events, setEvents] = useState<CalendarEvent[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.allSettled([
      apiFetch<Task[]>("/api/tasks"),
      apiFetch<Note[]>("/api/notes"),
      apiFetch<CalendarEvent[]>("/api/events"),
    ]).then(([tRes, nRes, eRes]) => {
      if (tRes.status === "fulfilled") setTasks(tRes.value);
      if (nRes.status === "fulfilled") setNotes(nRes.value);
      if (eRes.status === "fulfilled") setEvents(eRes.value);
      setLoading(false);
    });
  }, []);

  const pendingTasks = tasks.filter((t) => t.status !== "done");

  return (
    <div className="space-y-6">
      <section className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 rounded-2xl border bg-white p-6">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Welcome to Expert Assistant</h1>
          <p className="text-sm text-slate-600 mt-1">
            Today&apos;s overview: {pendingTasks.length} open tasks · {events.length} upcoming events · {notes.length} notes
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link href="/tasks">
            <Button size="sm"><Plus className="h-4 w-4 mr-1" /> New Task</Button>
          </Link>
          <Link href="/chat">
            <Button variant="outline" size="sm"><Sparkles className="h-4 w-4 mr-1" /> Ask AI</Button>
          </Link>
        </div>
      </section>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">Open Tasks</CardTitle>
            <CheckCircle2 className="h-4 w-4 text-blue-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{loading ? "—" : pendingTasks.length}</div>
            <p className="text-xs text-slate-500 mt-1">Synced from FastAPI + MongoDB</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">Upcoming Events</CardTitle>
            <CalendarClock className="h-4 w-4 text-emerald-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{loading ? "—" : events.length}</div>
            <p className="text-xs text-slate-500 mt-1">Deadlines &amp; sessions</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium">Recent Notes</CardTitle>
            <FileText className="h-4 w-4 text-amber-600" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{loading ? "—" : notes.length}</div>
            <p className="text-xs text-slate-500 mt-1">Ready for Day 2 RAG indexing</p>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}