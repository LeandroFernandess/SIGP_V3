import { useId, useState, type ComponentPropsWithRef } from "react";

import { Input } from "../../components/Input";
import { useDebounced } from "../../hooks/useDebounced";
import { useMarkers } from "./api";

/** Propriedades do {@link MarkerInput}. */
export type MarkerInputProps = Omit<ComponentPropsWithRef<"input">, "list" | "value"> & {
  label: string;
  value: string;
  error?: string | undefined;
  hint?: string | undefined;
};

/**
 * Nome de um marcador, com as sugestões dos que já existem (RF10.3). Usa
 * `<datalist>`: o teclado e o leitor de tela são os do navegador, e um nome novo
 * continua valendo.
 */
export function MarkerInput({ value, onFocus, ...props }: MarkerInputProps) {
  const listId = useId();
  // Só o campo em uso consulta: uma tabela com 30 linhas não faz 30 buscas.
  const [used, setUsed] = useState(false);
  const search = useDebounced(value.trim());
  const markers = useMarkers(search, 1, used);

  return (
    <>
      <Input
        {...props}
        value={value}
        list={listId}
        autoComplete="off"
        maxLength={120}
        onFocus={(event) => {
          setUsed(true);
          onFocus?.(event);
        }}
      />
      <datalist id={listId}>
        {markers.data?.results.map((marker) => (
          <option key={marker.id} value={marker.name} />
        ))}
      </datalist>
    </>
  );
}
