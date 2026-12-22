/**
 * Endereço do login que lembra a rota pedida (RF01.9). O Início é o destino
 * padrão, por isso não vira `next`.
 *
 * @param from - caminho com query, ex.: `/tarefas?pagina=2`
 */
export function loginPath(from: string): string {
  return from === "/" ? "/entrar" : `/entrar?next=${encodeURIComponent(from)}`;
}

/**
 * Valida o `next` recebido na URL: só caminhos desta própria origem, para o
 * login não servir de redirecionamento aberto.
 *
 * @param next - valor do parâmetro, se houver
 * @returns o caminho, ou `/` quando ele não é seguro
 */
export function safeNextPath(next: string | null): string {
  // `//host` é outro site; alguns desses valores nem são URL e fariam o `URL` lançar.
  if (!next?.startsWith("/") || /^\/[/\\]/.test(next)) return "/";
  const url = new URL(next, window.location.origin);
  const path = `${url.pathname}${url.search}${url.hash}`;
  const outside = url.origin !== window.location.origin || path.startsWith("//");
  return outside || url.pathname === "/entrar" ? "/" : path;
}
