/** Warns that the loaded dataset is fictional SAMPLE data. */
export function SampleBanner() {
  return (
    <div
      role="alert"
      className="border-b-2 border-amber-400 bg-amber-100 px-4 py-2 text-center text-base font-semibold text-amber-900"
    >
      SAMPLE DATA – fictional remedies for testing only. Not for clinical use.
    </div>
  );
}
