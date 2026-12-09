import type { ReactNode } from "react";
import { Num } from "./Num";

interface ButtonGroupOption<T extends string | number> {
  value: T;
  label: ReactNode;
}

interface ButtonGroupProps<T extends string | number> {
  label: string;
  options: ButtonGroupOption<T>[];
  value: T;
  onChange: (value: T) => void;
}

export function ButtonGroup<T extends string | number>({
  label,
  options,
  value,
  onChange,
}: ButtonGroupProps<T>) {
  return (
    <fieldset>
      <legend className="mb-2 font-sans text-xs font-medium text-cy-muted">{label}</legend>
      <div className="flex flex-wrap gap-2">
        {options.map((option) => {
          const selected = option.value === value;
          return (
            <button
              key={String(option.value)}
              type="button"
              aria-pressed={selected}
              onClick={() => onChange(option.value)}
              className={`rounded-full px-4 py-2.5 font-sans text-sm font-semibold transition-colors ${
                selected
                  ? "bg-cy-green text-black"
                  : "bg-cy-surface text-cy-text hover:bg-white/15"
              }`}
            >
              {typeof option.label === "string"
                ? option.label.split(/(\d+(?:[.–-]\d+)?)/g).map((part, index) =>
                    /^\d/.test(part) ? <Num key={`${part}-${index}`}>{part}</Num> : part,
                  )
                : option.label}
            </button>
          );
        })}
      </div>
    </fieldset>
  );
}
