/*
 * Referência visual do design system (PRD §12.1). Não faz parte do app: é
 * renderizada por `scripts/design-system.mjs` em design_system/design-system.html.
 */
import type { ReactNode } from "react";
import { MemoryRouter } from "react-router";

import { Avatar } from "../components/Avatar";
import { Badge } from "../components/Badge";
import { Button } from "../components/Button";
import { Card } from "../components/Card";
import { Checkbox } from "../components/Checkbox";
import { EmptyState } from "../components/EmptyState";
import { FileUpload } from "../components/FileUpload";
import { IconButton } from "../components/IconButton";
import { ImageUpload } from "../components/ImageUpload";
import { Input } from "../components/Input";
import { List } from "../components/List";
import { Logo } from "../components/Logo";
import { ModalPanel } from "../components/Modal";
import { Pagination } from "../components/Pagination";
import { Select } from "../components/Select";
import { Sidebar } from "../components/Sidebar";
import { Spinner } from "../components/Spinner";
import { Switch } from "../components/Switch";
import { TabBar } from "../components/TabBar";
import { Textarea } from "../components/Textarea";
import { Toast } from "../components/Toast";
import { Topbar } from "../components/Topbar";
import { Icon } from "../icons/Icon";
import { ICONS, type IconName } from "../icons/registry";
import { Illustration, ILLUSTRATIONS, type IllustrationName } from "../illustrations/Illustration";
import type { TokenMap } from "../lib/design/tokens";

const noop = () => undefined;

function Block({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="flex flex-col gap-3 border-t border-border pt-4">
      <h3 className="text-lg font-semibold">{title}</h3>
      {children}
    </div>
  );
}

const Row = ({ children }: { children: ReactNode }) => (
  <div className="flex flex-wrap items-center gap-3">{children}</div>
);

function Colors({ tokens }: { tokens: TokenMap }) {
  return (
    <ul className="grid grid-cols-2 gap-2 sm:grid-cols-3">
      {Object.entries(tokens).map(([name, hex]) => (
        <li key={name} className="flex items-center gap-2">
          <span
            className="size-10 shrink-0 rounded-sm border border-border-strong"
            style={{ background: `var(${name})` }}
          />
          <span className="min-w-0 text-sm">
            <code className="block break-all">{name}</code>
            <code className="text-muted">{hex}</code>
          </span>
        </li>
      ))}
    </ul>
  );
}

/** Todos os tokens, ícones e componentes num dos temas. */
function Theme({
  theme,
  title,
  tokens,
  shared,
}: {
  theme: "light" | "dark";
  title: string;
  tokens: TokenMap;
  shared: TokenMap;
}) {
  return (
    <section data-theme={theme} className="flex min-w-0 flex-col gap-5 bg-bg p-5 text-fg">
      <h2 className="text-2xl font-semibold">{title}</h2>

      <Block title="Cores">
        <Colors tokens={tokens} />
      </Block>

      <Block title="Tipografia, raios, sombras e movimento">
        <p className="font-display text-2xl">Título em fonte display</p>
        <p>Texto em fonte sem serifa.</p>
        <p className="text-fg-soft">Texto secundário.</p>
        <p className="text-muted">Legenda.</p>
        <p className="font-mono">SIGP01 · R$ 4.250,00</p>
        <Row>
          {(["rounded-sm shadow-sm", "rounded-md shadow-md", "rounded-md shadow-lg"] as const).map(
            (classes) => (
              <code key={classes} className={`border border-border bg-surface p-3 ${classes}`}>
                {classes}
              </code>
            ),
          )}
        </Row>
        <dl className="grid grid-cols-[auto_1fr] gap-x-3 text-sm">
          {Object.entries(shared).map(([name, value]) => (
            <div key={name} className="contents">
              <dt>
                <code>{name}</code>
              </dt>
              <dd className="text-muted">
                <code>{value}</code>
              </dd>
            </div>
          ))}
        </dl>
      </Block>

      <Block title="Logo e ícones">
        <Row>
          <Logo />
          <Logo compact />
        </Row>
        <ul className="grid grid-cols-3 gap-2 sm:grid-cols-5">
          {(Object.keys(ICONS) as IconName[]).map((name) => (
            <li key={name} className="flex flex-col items-center gap-1 text-xs">
              <Icon name={name} size={24} />
              {name}
            </li>
          ))}
        </ul>
        <Row>
          {([16, 20, 24] as const).map((size) => (
            <span key={size} className="flex items-center gap-1 text-sm">
              <Icon name="bell" size={size} />
              {size} px
            </span>
          ))}
        </Row>
      </Block>

      <Block title="Ilustrações">
        <ul className="grid grid-cols-2 gap-3 sm:grid-cols-3">
          {(Object.keys(ILLUSTRATIONS) as IllustrationName[]).map((name) => (
            <li key={name} className="flex flex-col items-center gap-1 text-xs">
              <Illustration name={name} />
              {name}
            </li>
          ))}
        </ul>
      </Block>

      <Block title="Button e IconButton">
        <Row>
          <Button>Primário</Button>
          <Button variant="secondary">Secundário</Button>
          <Button variant="ghost">Discreto</Button>
          <Button variant="danger">Excluir</Button>
          <Button disabled>Desabilitado</Button>
          <Button loading>Carregando</Button>
          <Button size="sm" icon="plus">
            Pequeno
          </Button>
        </Row>
        <Row>
          <IconButton icon="plus" label="Adicionar" variant="primary" />
          <IconButton icon="close" label="Fechar" variant="secondary" />
          <IconButton icon="settings" label="Configurar" />
          <IconButton icon="check" label="Concluir" disabled />
        </Row>
      </Block>

      <Block title="Input, Textarea e Select">
        <Input label="Título" placeholder="Renovar CNH" hint="Até 80 caracteres." />
        <Input label="E-mail" defaultValue="ana@" error="Informe um e-mail válido." required />
        <Input label="Código SIGP" defaultValue="SIGP07" disabled />
        <Textarea label="Observações" />
        <Select
          label="Prioridade"
          placeholder="Todas"
          options={[
            { value: "high", label: "Alta" },
            { value: "low", label: "Baixa" },
          ]}
        />
      </Block>

      <Block title="ImageUpload">
        <ImageUpload
          label="Escolher foto"
          extensions={["png"]}
          accept="image/png"
          typesLabel="PNG"
          subject="A foto"
          maxBytes={2 * 1024 * 1024}
          previewAlt="Prévia"
          hint="JPEG, PNG ou WebP, até 2 MB."
          file={null}
          onChange={noop}
        />
        <ImageUpload
          label="Trocar foto"
          extensions={["png"]}
          accept="image/png"
          typesLabel="PNG"
          subject="A foto"
          maxBytes={2 * 1024 * 1024}
          previewAlt="Prévia"
          error="A foto deve ter no máximo 2 MB."
          file={null}
          onChange={noop}
        />
      </Block>

      <Block title="FileUpload">
        <FileUpload
          title="Arquivo"
          label="Escolher arquivo"
          extensions={["pdf"]}
          accept=".pdf"
          typesLabel="PDF"
          subject="O arquivo"
          maxBytes={10 * 1024 * 1024}
          hint="PDF, até 10 MB."
          required
          file={null}
          onChange={noop}
        />
        <FileUpload
          title="Arquivo"
          label="Substituir arquivo"
          extensions={["pdf"]}
          accept=".pdf"
          typesLabel="PDF"
          subject="O arquivo"
          maxBytes={10 * 1024 * 1024}
          current={{ name: "escritura.pdf", size: 1572864 }}
          error="O arquivo deve ter no máximo 10 MB."
          file={null}
          onChange={noop}
        />
      </Block>

      <Block title="Checkbox e Switch">
        <Checkbox label="Aceito a política de privacidade" defaultChecked />
        <Checkbox label="Com erro" error="É obrigatório aceitar." />
        <Checkbox label="Desabilitado" disabled />
        <Switch label="Ligado" checked onChange={noop} />
        <Switch label="Desligado" checked={false} onChange={noop} />
        <Switch label="Desabilitado" checked={false} onChange={noop} disabled />
        <Switch label="Salvando" checked onChange={noop} loading />
      </Block>

      <Block title="Badge, Avatar e Spinner">
        <Row>
          <Badge>Casa</Badge>
          <Badge tone="danger">Vencido</Badge>
          <Badge tone="success">Concluído</Badge>
          <Badge tone="warning">Vence hoje</Badge>
        </Row>
        <Row>
          <Avatar name="Ana Beatriz" size="sm" />
          <Avatar name="Ana Beatriz" />
          <Avatar name="Ana Beatriz" size="lg" />
          <Spinner size={16} />
          <Spinner />
          <Spinner size={24} />
        </Row>
      </Block>

      <Block title="Card, List e Pagination">
        <Card title="Tarefas">4 tarefas pendentes</Card>
        <Card title="Cartão com link" to="/tarefas">
          Ganha borda forte no hover e no foco.
        </Card>
        <List
          caption={`Tarefas (${title})`}
          rows={[{ id: 1, title: "Renovar CNH" }]}
          rowKey={(row) => row.id}
          columns={[{ key: "title", header: "Título", render: (row) => row.title }]}
          actions={() => <IconButton icon="check" label="Concluir" />}
        />
        <Pagination page={5} pageCount={10} onPageChange={noop} label={`Paginação (${title})`} />
      </Block>

      <Block title="Modal, ConfirmModal e Toast">
        <ModalPanel
          title="Nova tarefa"
          description="Preencha os dados da tarefa."
          onClose={noop}
          footer={<Button>Salvar</Button>}
        >
          <Input label="Nome da tarefa" />
        </ModalPanel>
        <ModalPanel
          title="Desativar Compras"
          description="12 itens serão apagados."
          onClose={noop}
          footer={
            <>
              <Button variant="secondary">Cancelar</Button>
              <Button variant="danger" disabled>
                Excluir
              </Button>
            </>
          }
        >
          <Input label='Digite "Compras" para confirmar' />
        </ModalPanel>
        <Toast tone="success" message="Tarefa salva." onClose={noop} />
        <Toast tone="warning" message="A sessão está perto do fim." onClose={noop} />
        <Toast tone="error" message="Não foi possível salvar." onClose={noop} />
      </Block>

      <Block title="EmptyState">
        <EmptyState
          illustration="todos"
          headingLevel={3}
          title="Nenhuma tarefa"
          description="Crie a primeira para começar."
          action={<Button icon="plus">Nova tarefa</Button>}
        />
      </Block>

      <Block title="Topbar e TabBar">
        <Topbar onMenuClick={noop} menuOpen={false} menuId="menu-exemplo">
          <TabBar
            tabs={[
              { id: "home", label: "Início", icon: "home", closable: false },
              { id: "todos", label: "Tarefas", icon: "list-checks" },
            ]}
            activeId="todos"
            onSelect={noop}
            onClose={noop}
            onNew={noop}
          />
        </Topbar>
      </Block>

      <Block title="Sidebar">
        <div className="h-[34rem] overflow-hidden rounded-md border border-border [&>aside]:h-full">
          <Sidebar
            items={[
              { to: "/", label: "Início", icon: "home" },
              { to: "/tarefas", label: "Tarefas", icon: "list-checks" },
              { to: "/compras", label: "Compras", icon: "cart" },
            ]}
            footerItems={[{ to: "/configuracoes", label: "Configurações", icon: "settings" }]}
            user={{ name: "Ana Beatriz", code: "SIGP07" }}
            onSignOut={noop}
            onToggleCollapsed={noop}
          />
        </div>
      </Block>
    </section>
  );
}

/** A página inteira: os dois temas lado a lado em telas largas. */
export function Gallery({
  light,
  dark,
  shared,
}: {
  light: TokenMap;
  dark: TokenMap;
  shared: TokenMap;
}) {
  return (
    <MemoryRouter initialEntries={["/tarefas"]}>
      <header className="p-5">
        <h1 className="text-3xl font-semibold">SIGP — Design system</h1>
        <p className="text-fg-soft">
          EngendrarSystem com a paleta padrão do LF. Arquivo gerado por npm run design:build a
          partir de frontend/src/styles/tokens.css e dos componentes; não edite à mão.
        </p>
      </header>
      <main className="grid xl:grid-cols-2">
        <Theme theme="light" title="Tema claro" tokens={light} shared={shared} />
        <Theme theme="dark" title="Tema escuro" tokens={dark} shared={shared} />
      </main>
    </MemoryRouter>
  );
}
