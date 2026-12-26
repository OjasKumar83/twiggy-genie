import { Field } from '../../components/Field';
import { ChoiceCard, ChoiceGrid } from '../../components/ChoiceCard';
import { ALLERGENS } from '../../lib/labels';

const KNOWN = new Set(ALLERGENS.map((item) => item.value));

/** Splits saved allergies into the ticked boxes and the free-text "anything else". */
export const splitAllergens = (values: string[]) => ({
  picked: values.filter((value) => KNOWN.has(value)),
  other: values.filter((value) => !KNOWN.has(value)).join(', ').replace(/_/g, ' '),
});

export const joinAllergens = (picked: string[], other: string) => [
  ...picked,
  ...other
    .split(',')
    .map((word) => word.trim().slice(0, 64))
    .filter(Boolean),
];

interface PickerProps {
  picked: string[];
  other: string;
  onChange: (picked: string[], other: string) => void;
  hideLegend?: boolean;
}

export function AllergyPicker({ picked, other, onChange, hideLegend }: PickerProps) {
  return (
    <>
      <ChoiceGrid legend="Foods you are allergic to" hideLegend={hideLegend}>
        {ALLERGENS.map(({ value, label }) => (
          <ChoiceCard
            key={value}
            type="checkbox"
            name="allergens"
            value={value}
            label={label}
            checked={picked.includes(value)}
            onChange={(checked) =>
              onChange(checked ? [...picked, value] : picked.filter((item) => item !== value), other)
            }
          />
        ))}
      </ChoiceGrid>
      <Field
        label="Anything else? (optional)"
        hint="For example: fish, mushroom. Menus don’t label these, so we can only check dish names."
      >
        {(props) => <input {...props} value={other} onChange={(event) => onChange(picked, event.target.value)} />}
      </Field>
    </>
  );
}
