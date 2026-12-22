/** Lê o token CSRF do cookie `csrftoken`, definido pelo Django. */
export function getCsrfToken(cookies: string = document.cookie): string | undefined {
  const match = /(?:^|;\s*)csrftoken=([^;]*)/.exec(cookies);
  return match?.[1] ? decodeURIComponent(match[1]) : undefined;
}
