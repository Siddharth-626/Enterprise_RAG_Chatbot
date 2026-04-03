import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";

export interface MetadataFormValues {
  department: string;
  year: string;
  project: string;
}

interface MetadataFormProps {
  value: MetadataFormValues;
  onChange: (nextValue: MetadataFormValues) => void;
}

export function MetadataForm({ value, onChange }: MetadataFormProps) {
  return (
    <div className="grid gap-4 sm:grid-cols-3">
      <div className="space-y-2">
        <Label htmlFor="department">Department</Label>
        <Input
          id="department"
          placeholder="HR, Finance, Legal"
          value={value.department}
          onChange={(event) =>
            onChange({
              ...value,
              department: event.target.value,
            })
          }
        />
      </div>

      <div className="space-y-2">
        <Label htmlFor="year">Year</Label>
        <Input
          id="year"
          placeholder="2026"
          value={value.year}
          onChange={(event) =>
            onChange({
              ...value,
              year: event.target.value,
            })
          }
        />
      </div>

      <div className="space-y-2">
        <Label htmlFor="project">Project</Label>
        <Input
          id="project"
          placeholder="Apollo Migration"
          value={value.project}
          onChange={(event) =>
            onChange({
              ...value,
              project: event.target.value,
            })
          }
        />
      </div>
    </div>
  );
}
