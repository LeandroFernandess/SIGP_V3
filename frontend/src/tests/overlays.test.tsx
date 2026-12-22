import { act, fireEvent, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { ConfirmModal } from "../components/ConfirmModal";
import { Modal } from "../components/Modal";
import { TOAST_DURATION_MS, ToastProvider } from "../components/Toast";
import { useToast, type ToastInput } from "../components/toastContext";

function ModalDemo() {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button
        type="button"
        onClick={() => {
          setOpen(true);
        }}
      >
        Abrir
      </button>
      <Modal
        open={open}
        title="Editar"
        description="Altere o título."
        onClose={() => {
          setOpen(false);
        }}
        footer={<button type="button">Salvar</button>}
      >
        <input aria-label="Título" />
      </Modal>
    </>
  );
}

describe("Modal", () => {
  async function openModal() {
    render(<ModalDemo />);
    await userEvent.click(screen.getByRole("button", { name: "Abrir" }));
    return screen.getByRole("dialog", { name: "Editar" });
  }

  it("é um diálogo nomeado e descrito, com o foco dentro", async () => {
    const dialog = await openModal();

    expect(dialog.getAttribute("aria-modal")).toBe("true");
    expect(
      document.getElementById(dialog.getAttribute("aria-describedby") ?? "")?.textContent,
    ).toBe("Altere o título.");
    expect(dialog.contains(document.activeElement)).toBe(true);
  });

  it("prende o foco com Tab e Shift+Tab", async () => {
    await openModal();
    const close = screen.getByRole("button", { name: "Fechar" });
    const save = screen.getByRole("button", { name: "Salvar" });
    expect(document.activeElement).toBe(close);

    await userEvent.tab({ shift: true });
    expect(document.activeElement).toBe(save);
    await userEvent.tab();
    expect(document.activeElement).toBe(close);
    await userEvent.tab();
    await userEvent.tab();
    await userEvent.tab();
    expect(document.activeElement).toBe(close);
  });

  it("fecha com Esc e devolve o foco a quem abriu", async () => {
    await openModal();

    await userEvent.keyboard("{Escape}");

    expect(screen.queryByRole("dialog")).toBeNull();
    expect(document.activeElement).toBe(screen.getByRole("button", { name: "Abrir" }));
  });

  it("fecha pelo botão e pelo véu", async () => {
    await openModal();
    await userEvent.click(screen.getByRole("button", { name: "Fechar" }));
    expect(screen.queryByRole("dialog")).toBeNull();

    await userEvent.click(screen.getByRole("button", { name: "Abrir" }));
    const veil = document.querySelector("[data-scroll-lock] > [aria-hidden]");
    await userEvent.click(veil as Element);
    expect(screen.queryByRole("dialog")).toBeNull();
  });
});

describe("ConfirmModal", () => {
  const props = {
    open: true,
    title: "Desativar Compras",
    description: "12 itens serão apagados.",
  };

  it("só libera a confirmação com o texto exato", async () => {
    const onConfirm = vi.fn();
    render(
      <ConfirmModal
        {...props}
        confirmationText="Compras"
        onConfirm={onConfirm}
        onCancel={vi.fn()}
      />,
    );
    const input = screen.getByRole("textbox", { name: 'Digite "Compras" para confirmar' });
    const confirm = screen.getByRole("button", { name: "Excluir" });

    expect(document.activeElement).toBe(input);
    expect(confirm).toHaveProperty("disabled", true);
    await userEvent.type(input, "compras{Enter}");
    expect(onConfirm).not.toHaveBeenCalled();

    await userEvent.clear(input);
    await userEvent.type(input, "Compras");
    expect(confirm).toHaveProperty("disabled", false);
    await userEvent.click(confirm);
    expect(onConfirm).toHaveBeenCalledOnce();
  });

  it("sem texto para digitar, começa em Cancelar", async () => {
    const onCancel = vi.fn();
    render(<ConfirmModal {...props} onConfirm={vi.fn()} onCancel={onCancel} />);

    const cancel = screen.getByRole("button", { name: "Cancelar" });
    expect(document.activeElement).toBe(cancel);
    await userEvent.click(cancel);
    expect(onCancel).toHaveBeenCalledOnce();
  });

  it("carregando, não confirma de novo", () => {
    const onConfirm = vi.fn();
    render(<ConfirmModal {...props} loading onConfirm={onConfirm} onCancel={vi.fn()} />);
    const form = document.querySelector("form");

    fireEvent.submit(form as HTMLFormElement);

    expect(onConfirm).not.toHaveBeenCalled();
    expect(screen.getByRole("button", { name: "Excluir" })).toHaveProperty("disabled", true);
  });

  it("carregando, não pode ser fechado no meio da ação", async () => {
    const onCancel = vi.fn();
    render(<ConfirmModal {...props} loading onConfirm={vi.fn()} onCancel={onCancel} />);

    await userEvent.keyboard("{Escape}");
    await userEvent.click(screen.getByRole("button", { name: "Fechar" }));

    expect(screen.getByRole("button", { name: "Cancelar" })).toHaveProperty("disabled", true);
    expect(onCancel).not.toHaveBeenCalled();
  });

  it("fechado, não desenha nada", () => {
    render(<ConfirmModal {...props} open={false} onConfirm={vi.fn()} onCancel={vi.fn()} />);

    expect(screen.queryByRole("dialog")).toBeNull();
  });
});

function ToastDemo({ toast }: { toast: ToastInput }) {
  const show = useToast();
  return (
    <button
      type="button"
      onClick={() => {
        show(toast);
      }}
    >
      Avisar
    </button>
  );
}

describe("Toast", () => {
  afterEach(() => {
    vi.useRealTimers();
  });

  function show(toast: ToastInput) {
    vi.useFakeTimers();
    render(
      <ToastProvider>
        <ToastDemo toast={toast} />
      </ToastProvider>,
    );
    fireEvent.click(screen.getByRole("button", { name: "Avisar" }));
  }

  const wait = (ms: number) => {
    act(() => {
      vi.advanceTimersByTime(ms);
    });
  };

  it("anuncia o sucesso e some sozinho", () => {
    show({ tone: "success", message: "Tarefa salva." });

    expect(screen.getByRole("status").textContent).toBe("Sucesso: Tarefa salva.");
    wait(TOAST_DURATION_MS);
    expect(screen.queryByText("Tarefa salva.")).toBeNull();
  });

  it("erro é urgente e fica até ser fechado", () => {
    show({ tone: "error", message: "Não foi possível salvar." });

    expect(screen.getByRole("alert").textContent).toContain("Erro: Não foi possível salvar.");
    wait(TOAST_DURATION_MS * 2);
    fireEvent.click(screen.getByRole("button", { name: "Fechar aviso" }));
    expect(screen.queryByText("Não foi possível salvar.")).toBeNull();
  });

  it("pausa enquanto o mouse está sobre o aviso", () => {
    show({ tone: "warning", message: "Sessão perto do fim." });
    const toast = screen.getByText("Sessão perto do fim.").parentElement as HTMLElement;

    fireEvent.mouseEnter(toast);
    wait(TOAST_DURATION_MS * 2);
    expect(screen.getByText("Sessão perto do fim.")).toBeDefined();

    fireEvent.mouseLeave(toast);
    wait(TOAST_DURATION_MS);
    expect(screen.queryByText("Sessão perto do fim.")).toBeNull();
  });

  it("exige o provedor", () => {
    vi.spyOn(console, "error").mockImplementation(() => undefined);

    expect(() => render(<ToastDemo toast={{ tone: "success", message: "x" }} />)).toThrow(
      "ToastProvider",
    );
  });
});
