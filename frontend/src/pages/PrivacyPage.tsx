import type { ReactNode } from "react";
import { Link } from "react-router";

import { useDocumentTitle } from "../hooks/useDocumentTitle";
import { PublicLayout } from "./PublicLayout";

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="flex flex-col gap-2">
      <h2 className="text-xl font-semibold">{title}</h2>
      {children}
    </section>
  );
}

const LIST = "list-disc pl-5";

/**
 * Política de privacidade (RF17.2). Texto provisório, à espera de revisão
 * jurídica. Mudanças de conteúdo pedem nova `PRIVACY_POLICY_VERSION`.
 */
export function PrivacyPage() {
  useDocumentTitle("Política de privacidade");
  return (
    <PublicLayout>
      <article className="flex w-full max-w-prose flex-col gap-6 text-left">
        <h1 className="text-3xl font-semibold">Política de privacidade</h1>
        <p className="text-fg-soft">
          Texto provisório. <strong>[A VALIDAR jurídico]</strong> antes do uso em produção.
        </p>

        <Section title="Quais dados são tratados">
          <ul className={LIST}>
            <li>
              Da conta: nome completo, e-mail, código SIGP, senha (guardada só como código de
              verificação, que não permite recuperá-la) e a data e a versão deste aceite.
            </li>
            <li>
              Das seções que você ativar: tarefas, compras, renda, links, desejos, lembretes,
              documentos, livros de estudo e senhas do cofre (guardadas cifradas).
            </li>
            <li>
              <strong>Dados de saúde</strong>: exames, laudos e resultados. São dados pessoais
              sensíveis pela LGPD (art. 5º, II), assim como o que houver de pessoal nos documentos.
            </li>
          </ul>
        </Section>

        <Section title="Para que servem">
          <p>
            Só para o SIGP funcionar para você. Ninguém mais vê os seus registros pela aplicação. A
            base legal proposta é o seu consentimento (LGPD, art. 11, I).
          </p>
          <p>
            Recursos de inteligência artificial, quando existirem, terão um aceite próprio antes de
            qualquer envio de dados.
          </p>
        </Section>

        <Section title="Por quanto tempo ficam">
          <p>Os dados ficam enquanto a sua conta existir.</p>
          <p>
            Ao <strong>desativar uma seção</strong>, os registros e arquivos dela são apagados,
            depois de uma confirmação sua.
          </p>
          <p>
            Cópias de segurança (<strong>backup</strong>) cifradas podem guardar dados já apagados
            até expirarem. O prazo proposto é de no máximo 6 meses (7 cópias diárias, 4 semanais e 6
            mensais).
          </p>
        </Section>

        <Section title="Cookies deste site">
          <ul className={LIST}>
            <li>
              <code>sessionid</code>: mantém você conectado, por até 14 dias sem uso.
            </li>
            <li>
              <code>csrftoken</code>: protege os formulários contra envios forjados.
            </li>
            <li>
              <code>sigp_theme</code>: lembra o tema claro ou escuro neste navegador, por um ano.
            </li>
          </ul>
          <p>Não há cookies de publicidade nem de rastreamento.</p>
        </Section>

        <Section title="Seus direitos">
          <p>
            Você pode pedir acesso, correção, exportação e exclusão dos seus dados. A exportação e a
            exclusão da conta pela própria tela ainda estão em construção.
          </p>
        </Section>

        <Section title="Contato">
          <p>
            Fale com o responsável por esta instalação do SIGP, a pessoa que administra o sistema.{" "}
            <strong>[A VALIDAR]</strong> publicar aqui o canal de contato.
          </p>
        </Section>

        <Link to="/entrar" className="inline-flex min-h-11 items-center text-primary underline">
          Ir para Entrar
        </Link>
      </article>
    </PublicLayout>
  );
}
