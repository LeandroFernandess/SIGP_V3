import {
  useMutation,
  useQuery,
  useQueryClient,
  type UseMutationResult,
} from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { useSearchParams } from "react-router";

import { Button } from "../components/Button";
import { Card } from "../components/Card";
import { ConfirmModal } from "../components/ConfirmModal";
import { Input } from "../components/Input";
import { Spinner } from "../components/Spinner";
import { fieldError, formError, textValue, useFocusOnError } from "../features/auth/forms";
import { returnNotice } from "../features/auth/google";
import { GoogleForm } from "../features/auth/GoogleForm";
import { ReauthModal } from "../features/auth/ReauthModal";
import { useSession, type AccountState } from "../features/auth/sessionContext";
import { Icon } from "../icons/Icon";
import { api, ApiError } from "../lib/api";
import {
  listProviderAccounts,
  unlinkProviderAccount,
  type ProviderAccount,
} from "../lib/api/allauth";
import type { components } from "../lib/api/schema";
import { SettingsHeader } from "./SettingsHeader";
import { useDirtyForm } from "../tabs/useDirtyForm";

const PATH = "/configuracoes/seguranca";

const UNLINK_REFUSALS: Record<string, string> = {
  no_password: "Defina uma senha antes de desvincular o Google.",
  disconnect_last: "Defina uma senha antes de desvincular o Google.",
  account_not_found: "Este vínculo não existe mais. Recarregue a página.",
  reauth_required: "A confirmação venceu. Confirme a sua senha de novo para desvincular.",
};

/** Resultado de uma ação. A região fica na tela para o leitor de tela anunciar. */
function Notice({ tone, message }: { tone: "error" | "success"; message: string | undefined }) {
  const error = tone === "error";
  return (
    <div role={error ? "alert" : "status"}>
      {message && (
        <p
          className={`status-enter mb-3 flex items-start gap-2 ${error ? "text-danger" : "text-fg"}`}
        >
          <Icon name={error ? "alert-circle" : "check-circle"} className="mt-0.5" />
          {message}
        </p>
      )}
    </div>
  );
}

/** Os campos da senha nova. Só existem quando dá para defini-la. */
function PasswordForm({
  save,
}: {
  save: UseMutationResult<unknown, Error, components["schemas"]["PasswordSet"]>;
}) {
  const form = useFocusOnError(save.error);
  const [typed, setTyped] = useState(false);
  useDirtyForm(typed);

  return (
    <form
      ref={form}
      noValidate
      className="flex flex-col gap-4"
      onInput={(event) => {
        const fields = event.currentTarget.querySelectorAll("input");
        setTyped([...fields].some((field) => field.value !== ""));
      }}
      onSubmit={(event) => {
        event.preventDefault();
        const data = new FormData(event.currentTarget);
        save.mutate({
          new_password: textValue(data, "new_password"),
          new_password_confirm: textValue(data, "new_password_confirm"),
        });
      }}
    >
      <Input
        label="Nova senha"
        name="new_password"
        type="password"
        autoComplete="new-password"
        hint="Pelo menos 8 caracteres. Evite senhas comuns ou só números."
        required
        error={fieldError(save.error, "new_password")}
      />
      <Input
        label="Confirme a nova senha"
        name="new_password_confirm"
        type="password"
        autoComplete="new-password"
        required
        error={fieldError(save.error, "new_password_confirm")}
      />
      <Button type="submit" loading={save.isPending}>
        Definir senha
      </Button>
    </form>
  );
}

/** "Trocar senha" para quem já tem uma (RF05.4, CA-05.1). */
function ChangePasswordForm() {
  const { refresh } = useSession();
  const [typed, setTyped] = useState(false);
  useDirtyForm(typed);
  const save = useMutation({
    mutationFn: (body: components["schemas"]["PasswordChange"]) =>
      api.post("/api/v1/auth/password/change/", { body }),
    // A confirmação recente vale para a senha antiga: a sessão diz de novo.
    onSuccess: refresh,
    onError: (error) => {
      // A conta já não tem senha: a sessão diz o que mostrar.
      if (error instanceof ApiError && error.code === "password_not_set") refresh();
    },
  });
  const form = useFocusOnError(save.error);

  return (
    <form
      ref={form}
      noValidate
      onInput={(event) => {
        const fields = event.currentTarget.querySelectorAll("input");
        setTyped([...fields].some((field) => field.value !== ""));
        if (save.isSuccess) save.reset();
      }}
      onSubmit={(event) => {
        event.preventDefault();
        if (save.isPending) return;
        const element = event.currentTarget;
        const data = new FormData(element);
        save.mutate(
          {
            current_password: textValue(data, "current_password"),
            new_password: textValue(data, "new_password"),
            new_password_confirm: textValue(data, "new_password_confirm"),
          },
          {
            onSuccess: () => {
              element.reset();
              setTyped(false);
            },
          },
        );
      }}
    >
      <Notice
        tone="success"
        message={
          save.isSuccess
            ? "Senha trocada. Nos outros aparelhos será preciso entrar de novo."
            : undefined
        }
      />
      <Notice tone="error" message={formError(save.error)} />
      {/* As regiões vazias ficam fora do espaçamento dos campos. */}
      <div className="flex flex-col gap-4">
        <Input
          label="Senha atual"
          name="current_password"
          type="password"
          autoComplete="current-password"
          required
          error={fieldError(save.error, "current_password")}
        />
        <Input
          label="Nova senha"
          name="new_password"
          type="password"
          autoComplete="new-password"
          hint="Pelo menos 8 caracteres. Evite senhas comuns ou só números."
          required
          error={fieldError(save.error, "new_password")}
        />
        <Input
          label="Confirme a nova senha"
          name="new_password_confirm"
          type="password"
          autoComplete="new-password"
          required
          error={fieldError(save.error, "new_password_confirm")}
        />
        {/* Sem `loading`: desativado durante o envio, o botão perderia o foco. */}
        <Button type="submit" aria-busy={save.isPending || undefined}>
          {save.isPending && <Spinner decorative size={16} />}
          Trocar senha
        </Button>
      </div>
    </form>
  );
}

/**
 * A senha da conta: trocar, para quem tem uma, ou definir a primeira, para quem
 * entrou pelo Google (RF01.5a). Só aparece a opção que se aplica (RF05.4).
 */
function PasswordCard({ account, code }: { account: AccountState; code: string }) {
  const { refresh } = useSession();
  const save = useMutation({
    mutationFn: (body: components["schemas"]["PasswordSet"]) =>
      api.post("/api/v1/auth/password/set/", { body }),
    onSuccess: refresh,
    onError: (error) => {
      // A confirmação venceu (ou a senha já existe): a sessão diz o que mostrar.
      if (error instanceof ApiError && Object.keys(error.fields).length === 0) refresh();
    },
  });

  // Recém-definida: a mensagem fica, e a troca aparece na próxima visita.
  const changes = account.hasPassword && !save.isSuccess;

  return (
    <Card title={changes ? "Trocar senha" : "Senha"}>
      <Notice
        tone="success"
        message={
          save.isSuccess
            ? `Senha definida. Agora você também entra com o código ${code} e a senha.`
            : undefined
        }
      />
      <Notice tone="error" message={formError(save.error)} />
      {changes ? (
        <ChangePasswordForm />
      ) : save.isSuccess ? null : !account.reauthRecent ? (
        <div className="flex flex-col gap-3">
          <p className="text-fg-soft">
            Antes de criar a senha, confirme no Google que é você mesmo. A confirmação vale por 5
            minutos.
          </p>
          <GoogleForm
            process="login"
            callbackUrl={PATH}
            label="Confirmar com o Google"
            variant="primary"
          />
        </div>
      ) : (
        <PasswordForm save={save} />
      )}
    </Card>
  );
}

/** Vincular e desvincular o Google (RF01.5b, RF01.10). */
function GoogleCard({ account }: { account: AccountState }) {
  const { refresh } = useSession();
  const queryClient = useQueryClient();
  const queryKey = ["google-accounts"];
  const accounts = useQuery({
    queryKey,
    queryFn: listProviderAccounts,
    // A própria tela oferece "Tentar de novo".
    retry: false,
  });
  const [chosen, setChosen] = useState<ProviderAccount>();
  const [reauthFor, setReauthFor] = useState<"link" | "unlink">();
  const unlink = useMutation({
    mutationFn: unlinkProviderAccount,
    onSettled: () => {
      setChosen(undefined);
      return queryClient.invalidateQueries({ queryKey });
    },
    onError: (error) => {
      // A confirmação venceu: a sessão volta a pedir a senha antes do desvínculo.
      if (error instanceof ApiError && error.code === "reauth_required") refresh();
    },
  });
  const google = accounts.data?.find((item) => item.provider.id === "google");
  // Sem senha não há o que confirmar: o servidor recusa o desvínculo (CA-01.16).
  const asksPassword = account.hasPassword && !account.reauthRecent;
  const refusal =
    unlink.error &&
    ((unlink.error instanceof ApiError ? UNLINK_REFUSALS[unlink.error.code] : undefined) ??
      "Não foi possível desvincular o Google. Tente novamente.");

  return (
    <Card title="Google">
      <Notice tone="success" message={unlink.isSuccess ? "Google desvinculado." : undefined} />
      <Notice tone="error" message={refusal ?? undefined} />
      {accounts.isPending ? (
        <Spinner size={24} />
      ) : accounts.isError ? (
        <div className="flex flex-col gap-3">
          <p role="alert">Não foi possível consultar o vínculo com o Google.</p>
          <Button
            variant="secondary"
            onClick={() => {
              void accounts.refetch();
            }}
          >
            Tentar de novo
          </Button>
        </div>
      ) : google ? (
        <div className="flex flex-col gap-3">
          <p className="text-fg-soft">Conta vinculada:</p>
          <p className="font-semibold break-all">{google.display}</p>
          <Button
            variant="secondary"
            onClick={() => {
              unlink.reset();
              if (asksPassword) setReauthFor("unlink");
              else setChosen(google);
            }}
          >
            Desvincular Google
          </Button>
        </div>
      ) : asksPassword ? (
        <div className="flex flex-col gap-3">
          <p className="text-fg-soft">
            Para vincular o Google, confirme a sua senha atual. A confirmação vale por 5 minutos.
          </p>
          <Button
            variant="secondary"
            icon="google"
            onClick={() => {
              unlink.reset();
              setReauthFor("link");
            }}
          >
            Vincular Google
          </Button>
        </div>
      ) : (
        <div className="flex flex-col gap-3">
          <p className="text-fg-soft">
            Vincule a sua conta Google para entrar sem digitar a senha.
          </p>
          <GoogleForm process="connect" callbackUrl={PATH} label="Vincular Google" />
        </div>
      )}
      <ConfirmModal
        open={chosen !== undefined}
        title="Desvincular Google?"
        description="Você deixa de entrar com esta conta Google. O código e a senha continuam valendo."
        confirmLabel="Desvincular"
        loading={unlink.isPending}
        onConfirm={() => {
          if (chosen) unlink.mutate(chosen);
        }}
        onCancel={() => {
          setChosen(undefined);
        }}
      />
      <ReauthModal
        open={reauthFor !== undefined}
        description={
          reauthFor === "unlink"
            ? "Para desvincular o Google, confirme a sua senha atual. A confirmação vale por 5 minutos."
            : "Para vincular o Google, confirme a sua senha atual. A confirmação vale por 5 minutos."
        }
        onConfirmed={() => {
          const action = reauthFor;
          setReauthFor(undefined);
          // A senha já foi confirmada: o desvínculo segue para a confirmação final.
          if (action === "unlink" && google) setChosen(google);
        }}
        onCancel={() => {
          setReauthFor(undefined);
        }}
      />
    </Card>
  );
}

/** Tela `/configuracoes/seguranca`. */
export function SecurityPage() {
  const { session } = useSession();
  const [params, setParams] = useSearchParams();
  // Guarda a mensagem da volta do Google antes de limpar o endereço.
  const [arrival] = useState(() => returnNotice(params));
  useEffect(() => {
    if (params.size > 0) setParams({}, { replace: true });
  }, [params, setParams]);

  // A rota já é privada (`RequireSession`).
  if (session.status !== "authenticated") return null;
  const { account, user } = session;

  return (
    <div className="max-w-md">
      <SettingsHeader title="Segurança" />
      {arrival && <Notice {...arrival} />}
      <div className="flex flex-col gap-4">
        <PasswordCard account={account} code={user.code} />
        <GoogleCard account={account} />
      </div>
    </div>
  );
}
