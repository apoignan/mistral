import { createFileRoute } from "@tanstack/react-router";
import { queryOptions, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import { mentaalImport, mentaalResults } from "@/api/generated/sdk.gen";
import type { MentaalResultResponse } from "@/api/generated/types.gen";
import { refusal, unwrap } from "@/api/unwrap";

const resultsQuery = queryOptions({
  queryKey: ["mentaal-results"],
  queryFn: () => unwrap(mentaalResults()),
});

const ResultCard = ({ result }: { result: MentaalResultResponse }) => (
  <article className="rounded-lg border border-slate-200 p-4">
    <h2 className="text-lg font-semibold">{result.title}</h2>
    <p className="text-sm text-slate-500">{result.patient_url}</p>
    <details className="mt-2">
      <summary className="cursor-pointer text-sm font-medium">Voir le contenu extrait</summary>
      <pre className="mt-2 max-h-96 overflow-auto whitespace-pre-wrap text-sm">{result.content}</pre>
    </details>
    <a className="mt-2 block text-sm text-blue-600" href={result.source_url} target="_blank" rel="noreferrer">
      Source PDF
    </a>
  </article>
);

const Home = () => {
  const [patientUrl, setPatientUrl] = useState("");
  const queryClient = useQueryClient();
  const { data = [], isLoading, error } = useQuery(resultsQuery);
  const importMutation = useMutation({
    mutationFn: () => unwrap(mentaalImport({ body: { patient_url: patientUrl } })),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["mentaal-results"] }),
  });

  return (
    <main className="mx-auto flex min-h-full max-w-3xl flex-col gap-6 p-8">
      <header>
        <h1 className="text-3xl font-semibold">Résultats Mentaal</h1>
        <p className="mt-1 text-slate-600">Importez les PDF d’une fiche patient et consultez les résultats extraits.</p>
      </header>

      <form
        className="flex flex-col gap-2 sm:flex-row"
        onSubmit={(event) => {
          event.preventDefault();
          importMutation.mutate();
        }}
      >
        <input
          className="flex-1 rounded-md border border-slate-300 px-3 py-2"
          type="url"
          required
          placeholder="https://mentaal.org/fr/patients/..."
          value={patientUrl}
          onChange={(event) => setPatientUrl(event.target.value)}
        />
        <button
          className="rounded-md bg-slate-900 px-4 py-2 text-white disabled:opacity-50"
          type="submit"
          disabled={importMutation.isPending}
        >
          {importMutation.isPending ? "Import en cours…" : "Importer les PDF"}
        </button>
      </form>

      {importMutation.isSuccess && <p className="text-sm text-green-700">Import démarré : {importMutation.data.execution_id}</p>}
      {importMutation.error && <p className="text-sm text-red-700">{refusal(importMutation.error).message}</p>}
      {error && <p className="text-sm text-red-700">{refusal(error).message}</p>}
      {isLoading && <p>Chargement des résultats…</p>}

      <section className="flex flex-col gap-3">
        {data.map((result) => (
          <ResultCard key={result.source_url} result={result} />
        ))}
        {!isLoading && data.length === 0 && <p className="text-slate-500">Aucun résultat importé pour le moment.</p>}
      </section>
    </main>
  );
};

export const Route = createFileRoute("/")({
  component: Home,
});
