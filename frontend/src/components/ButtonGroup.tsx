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
  selectedTone?: "green" | "orange" | "red" | "purple" | ((value: T) => "green" | "orange" | "red" | "purple");
}

export function ButtonGroup<T extends string | number>({
  label,
  options,
  value,
  onChange,
  selectedTone = "green",
}: ButtonGroupProps<T>) {
  return (
    <fieldset>
      <legend className="mb-2 font-sans text-xs font-medium text-cy-muted">{label}</legend>
      <div className="flex flex-wrap gap-2">
        {options.map((option) => {
          const selected = option.value === value;
          const tone =
            typeof selectedTone === "function" ? selectedTone(option.value) : selectedTone;
          const selectedClass = {
            green: "bg-cy-green text-black",
            orange: "bg-cy-orange text-black",
            red: "bg-cy-red text-white",
            purple: "bg-[#CF00B4] text-white",
          }[tone];
          return (
            <button
              key={String(option.value)}
              type="button"
              aria-pressed={selected}
              onClick={() => onChange(option.value)}
              className={`rounded-full px-4 py-2.5 font-sans text-sm font-semibold transition-colors ${
                selected
                  ? selectedClass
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
