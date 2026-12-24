import { useState } from "react";
import { Link } from "react-router";

import { Avatar } from "../components/Avatar";
import { Button } from "../components/Button";
import { Card } from "../components/Card";
import { Input } from "../components/Input";
import { LoadError } from "../components/LoadError";
import { Spinner } from "../components/Spinner";
import { fieldError, formError, textValue, useFocusOnError } from "../features/auth/forms";
import { useSession } from "../features/auth/sessionContext";
import { useProfile, useSaveProfile, type Profile } from "../features/settings/profile";
import { Icon } from "../icons/Icon";
import { useDirtyForm } from "../tabs/useDirtyForm";
import { FormError, LINK_CLASS } from "./auth/AuthLayout";
import { SettingsHeader } from "./SettingsHeader";

/** Nome e e-mail. O código aparece no cabeçalho e não tem campo (CA-05.2). */
function ProfileForm({ profile }: { profile: Profile }) {
  const { session } = useSession();
  const hasPassword = session.status === "authenticated" && session.account.hasPassword;
  const save = useSaveProfile();
  const form = useFocusOnError(save.error);
  const [fullName, setFullName] = useState(profile.full_name);
  const [email, setEmail] = useState(profile.email);
  const [loaded, setLoaded] = useState(profile);
  // O perfil salvo noutra guia chega aqui: o campo não mexido o adota (RF18.5).
  if (loaded !== profile) {
    setLoaded(profile);
    if (fullName === loaded.full_name) setFullName(profile.full_name);
    if (email === loaded.email) setEmail(profile.email);
  }
  useDirtyForm(fullName !== profile.full_name || email !== profile.email);
  const passwordError = fieldError(save.error, "current_password");
  // Trocar o e-mail de uma conta com senha pede a senha atual (RF05.1). Se a API
  // a pedir de todo jeito (senha definida em outra aba), o campo aparece.
  const asksPassword =
    (hasPassword && email.trim() !== profile.email) || passwordError !== undefined;

  return (
    <form
      ref={form}
      noValidate
      className="flex flex-col gap-4"
      onSubmit={(event) => {
        event.preventDefault();
        const password = textValue(new FormData(event.currentTarget), "current_password");
        save.mutate(
          {
            full_name: fullName,
            email,
            ...(asksPassword && { current_password: password }),
          },
          {
            onSuccess: (saved) => {
              setFullName(saved.full_name);
              setEmail(saved.email);
            },
          },
        );
      }}
    >
      {/* A região existe antes da mensagem, para o leitor de tela anunciar. */}
      <div role="status" className="empty:-mb-4">
        {save.isSuccess && (
          <p className="status-enter flex items-center gap-2">
            <Icon name="check-circle" />
            Perfil atualizado.
          </p>
        )}
      </div>
      <FormError message={formError(save.error)} />
      <Input
        label="Nome completo"
        name="full_name"
        autoComplete="name"
        maxLength={150}
        required
        value={fullName}
        onChange={(event) => {
          setFullName(event.target.value);
          if (save.isSuccess) save.reset();
        }}
        error={fieldError(save.error, "full_name")}
      />
      <Input
        label="E-mail"
        name="email"
        type="email"
        autoComplete="email"
        required
        value={email}
        onChange={(event) => {
          setEmail(event.target.value);
          if (save.isSuccess) save.reset();
        }}
        error={fieldError(save.error, "email")}
      />
      {asksPassword && (
        <Input
          label="Senha atual"
          name="current_password"
          type="password"
          autoComplete="current-password"
          hint="Para trocar o e-mail, confirme a sua senha atual."
          required
          error={passwordError}
        />
      )}
      <Button type="submit" loading={save.isPending}>
        Salvar
      </Button>
    </form>
  );
}

/** Tela `/configuracoes/perfil`. */
export function ProfilePage() {
  const profile = useProfile();

  return (
    <div className="max-w-md">
      <SettingsHeader title="Perfil" />
      <Card>
        {profile.data ? (
          <>
            <div className="mb-4 flex items-center gap-4">
              <Avatar
                name={profile.data.full_name}
                src={profile.data.avatar_url ?? undefined}
                size="lg"
              />
              <Link to="/configuracoes/foto-e-tema" className={LINK_CLASS}>
                {profile.data.avatar_url ? "Trocar a foto" : "Adicionar uma foto"}
              </Link>
            </div>
            <ProfileForm profile={profile.data} />
          </>
        ) : profile.isError ? (
          <LoadError
            message="Não foi possível carregar o seu perfil."
            onRetry={() => {
              void profile.refetch();
            }}
          />
        ) : (
          <Spinner size={24} />
        )}
      </Card>
    </div>
  );
}
