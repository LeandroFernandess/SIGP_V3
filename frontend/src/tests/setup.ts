import { cleanup } from "@testing-library/react";
import { afterEach } from "vitest";

afterEach(() => {
  cleanup();
  // As guias ficam no sessionStorage e a rota na barra de endereço: cada teste começa limpo.
  if (typeof window !== "undefined") {
    window.sessionStorage.clear();
    window.history.replaceState(null, "", "/");
  }
});
