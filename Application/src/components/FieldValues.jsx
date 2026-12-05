function FieldValues() {
  const values = [
    {
      title: "Built for the field",
      description: "Made around the shift, the street and the site, not the desk."
    },
    {
      title: "Prompts, not puzzles",
      description: "Plain, timely nudges a worker can act on in a few seconds."
    },
    {
      title: "Works on a weak signal",
      description: "Light on data, so it keeps helping where coverage is thin."
    }
  ];

  return (
    <section className="section inverse field-values">
      <div className="container value-grid">
        {values.map((value, index) => (
          <article key={index}>
            <h3>{value.title}</h3>
            <p>{value.description}</p>
          </article>
        ))}
      </div>
    </section>
  );
}

export default FieldValues;
