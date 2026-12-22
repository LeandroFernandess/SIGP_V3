import { useState } from "react";

import { Badge, type BadgeTone } from "../components/Badge";
import { IconButton } from "../components/IconButton";
import { List } from "../components/List";
import { useToast } from "../components/toastContext";

interface DemoTask {
  id: number;
  title: string;
  category: string;
  priority: { label: string; tone: BadgeTone };
}

const TASKS: readonly DemoTask[] = [
  {
    id: 1,
    title: "Renovar CNH",
    category: "Documentos",
    priority: { label: "Alta", tone: "danger" },
  },
  {
    id: 2,
    title: "Comprar ração",
    category: "Compras",
    priority: { label: "Média", tone: "warning" },
  },
  {
    id: 3,
    title: "Ligar para a mãe",
    category: "Casa",
    priority: { label: "Baixa", tone: "neutral" },
  },
];

/** Tarefas com dados fictícios, para exercitar lista e avisos até a Sprint 6. */
export function TodosDemoPage() {
  const toast = useToast();
  const [tasks, setTasks] = useState(TASKS);

  return (
    <>
      <h1 className="mb-4 text-2xl font-semibold">Lista de tarefas</h1>
      <List
        caption="Tarefas"
        rows={tasks}
        rowKey={(task) => task.id}
        columns={[
          { key: "title", header: "Título", render: (task) => task.title },
          {
            key: "category",
            header: "Categoria",
            render: (task) => <Badge>{task.category}</Badge>,
          },
          {
            key: "priority",
            header: "Prioridade",
            render: (task) => <Badge tone={task.priority.tone}>{task.priority.label}</Badge>,
          },
        ]}
        actions={(task) => (
          <IconButton
            icon="check"
            label={`Concluir ${task.title}`}
            onClick={() => {
              setTasks((current) => current.filter((item) => item.id !== task.id));
              toast({ tone: "success", message: `"${task.title}" concluída.` });
            }}
          />
        )}
      />
    </>
  );
}
