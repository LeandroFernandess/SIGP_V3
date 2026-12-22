import { useState } from "react";

import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { Badge, type BadgeTone } from "../components/Badge";
import { ConfirmModal } from "../components/ConfirmModal";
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
  useDocumentTitle("Tarefas");
  const toast = useToast();
  const [tasks, setTasks] = useState(TASKS);
  const [removing, setRemoving] = useState<DemoTask>();
  const remove = (id: number) => {
    setTasks((current) => current.filter((item) => item.id !== id));
  };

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
          <>
            <IconButton
              icon="check"
              label={`Concluir ${task.title}`}
              onClick={() => {
                remove(task.id);
                toast({ tone: "success", message: `"${task.title}" concluída.` });
              }}
            />
            <IconButton
              icon="trash"
              label={`Excluir ${task.title}`}
              onClick={() => {
                setRemoving(task);
              }}
            />
          </>
        )}
      />
      <ConfirmModal
        open={removing !== undefined}
        title="Excluir tarefa"
        description={`"${removing?.title ?? ""}" será apagada.`}
        onCancel={() => {
          setRemoving(undefined);
        }}
        onConfirm={() => {
          if (removing) remove(removing.id);
          setRemoving(undefined);
          toast({ tone: "success", message: "Tarefa excluída." });
        }}
      />
    </>
  );
}
