import { useEffect, useRef, useState } from "react";

import { Avatar } from "../components/Avatar";
import { Button } from "../components/Button";
import { Card } from "../components/Card";
import { ConfirmModal } from "../components/ConfirmModal";
import { ImageUpload } from "../components/ImageUpload";
import { LoadError } from "../components/LoadError";
import { Spinner } from "../components/Spinner";
import { Switch } from "../components/Switch";
import { fieldError, formError } from "../features/auth/forms";
import { PHOTO_RULES, useRemovePhoto, useUploadPhoto } from "../features/settings/photo";
import { useProfile, type Profile } from "../features/settings/profile";
import { useThemeChoice } from "../features/settings/theme";
import { Icon } from "../icons/Icon";
import { useTheme } from "../lib/theme";
import { useDirtyForm } from "../tabs/useDirtyForm";
import { FormError } from "./auth/AuthLayout";
import { SettingsHeader } from "./SettingsHeader";

/** A foto atual, a escolha de outra e a remoção (CA-04.1 a CA-04.3). */
function PhotoForm({ profile }: { profile: Profile }) {
  const [file, setFile] = useState<File | null>(null);
  const [confirming, setConfirming] = useState(false);
  const input = useRef<HTMLInputElement>(null);
  const upload = useUploadPhoto();
  const remove = useRemovePhoto();
  useDirtyForm(file !== null);
  const refusal = fieldError(upload.error, "avatar");
  const failure = formError(upload.error) ?? formError(remove.error);
  const busy = upload.isPending || remove.isPending;
  const done = upload.isSuccess
    ? "Foto atualizada."
    : remove.isSuccess
      ? "Foto removida."
      : undefined;
  // O botão clicado some com o sucesso: o foco vai para a escolha de foto, depois
  // de o campo ser liberado e de o diálogo devolver o foco a quem o abriu.
  const refocus = useRef(false);
  const focusInput = () => {
    refocus.current = true;
  };
  useEffect(() => {
    if (!refocus.current || busy || confirming) return;
    refocus.current = false;
    input.current?.focus();
  });

  return (
    <form
      noValidate
      className="flex flex-col gap-4"
      onSubmit={(event) => {
        event.preventDefault();
        if (!file || busy) return;
        remove.reset();
        upload.mutate(file, {
          onSuccess: () => {
            setFile(null);
            focusInput();
          },
          onError: focusInput,
        });
      }}
    >
      <div role="status" className="empty:-mb-4">
        {done && (
          <p className="status-enter flex items-center gap-2">
            <Icon name="check-circle" />
            {done}
          </p>
        )}
      </div>
      <FormError message={failure} />
      <Avatar name={profile.full_name} src={profile.avatar_url ?? undefined} size="lg" />
      <ImageUpload
        {...PHOTO_RULES}
        label={profile.avatar_url ? "Trocar foto" : "Escolher foto"}
        previewAlt="Prévia da foto escolhida"
        hint="JPEG, PNG ou WebP, até 2 MB. A foto é reduzida e os dados da câmera são apagados."
        file={file}
        error={refusal}
        disabled={busy}
        inputRef={input}
        onChange={(next) => {
          setFile(next);
          upload.reset();
          remove.reset();
        }}
      />
      {file && (
        <Button type="submit" loading={upload.isPending}>
          Salvar foto
        </Button>
      )}
      {profile.avatar_url && (
        <Button
          variant="secondary"
          icon="trash"
          disabled={busy}
          onClick={() => {
            setConfirming(true);
          }}
        >
          Remover foto
        </Button>
      )}
      <ConfirmModal
        open={confirming}
        title="Remover a foto?"
        description="O arquivo é apagado e o SIGP volta a mostrar as suas iniciais."
        confirmLabel="Remover"
        loading={remove.isPending}
        onConfirm={() => {
          upload.reset();
          remove.mutate(undefined, {
            onSuccess: focusInput,
            onSettled: () => {
              setConfirming(false);
            },
          });
        }}
        onCancel={() => {
          setConfirming(false);
        }}
      />
    </form>
  );
}

/** Tela `/configuracoes/foto-e-tema`. */
export function PhotoAndThemePage() {
  const profile = useProfile();
  const theme = useTheme();
  const chooseTheme = useThemeChoice();

  return (
    <div className="max-w-md">
      <SettingsHeader title="Foto e tema" />
      <div className="flex flex-col gap-4">
        <Card title="Foto de perfil">
          {profile.data ? (
            <PhotoForm profile={profile.data} />
          ) : profile.isError ? (
            <LoadError
              message="Não foi possível carregar a sua foto."
              onRetry={() => {
                void profile.refetch();
              }}
            />
          ) : (
            <Spinner size={24} />
          )}
        </Card>
        <Card title="Tema">
          <p className="mb-2 text-fg-soft">
            Vale em todas as guias e acompanha a sua conta nos outros aparelhos.
          </p>
          <Switch
            label="Tema escuro"
            checked={theme === "dark"}
            onChange={(dark) => {
              chooseTheme(dark ? "dark" : "light");
            }}
          />
        </Card>
      </div>
    </div>
  );
}
