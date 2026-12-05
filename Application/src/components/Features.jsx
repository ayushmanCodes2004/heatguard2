function Features() {
  const features = [
    {
      icon: (
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <path d="M12 3v2m0 14v2M3 12h2m14 0h2m-15.4-6.4 1.4 1.4m10 10 1.4 1.4m0-12.8-1.4 1.4m-10 10-1.4 1.4"/>
          <circle cx="12" cy="12" r="4"/>
        </svg>
      ),
      title: "Real-time heat index alerts",
      description: "Live heat index for your exact location, with a clear warning before conditions turn dangerous."
    },
    {
      icon: (
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <path d="M12 22s8-4 8-11V5l-8-3-8 3v6c0 7 8 11 8 11Z"/>
          <path d="M12 7v5l3 2"/>
        </svg>
      ),
      title: "Hydration reminders",
      description: "Timed prompts to drink water, adjusted to the temperature and how hard you are working."
    },
    {
      icon: (
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <circle cx="12" cy="12" r="9"/>
          <path d="M12 7v5l3 2"/>
        </svg>
      ),
      title: "Rest-break scheduling",
      description: "Suggested shade and rest breaks that grow more frequent as the heat risk climbs."
    },
    {
      icon: (
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <path d="M20 10c0 5-8 12-8 12S4 15 4 10a8 8 0 1 1 16 0Z"/>
          <circle cx="12" cy="10" r="2.5"/>
        </svg>
      ),
      title: "Nearby cooling spots",
      description: "Find shaded areas, water points and cool indoor stops close to your route."
    },
    {
      icon: (
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <path d="M3 20h18M5 20V8l7-5 7 5v12M9 20v-6h6v6"/>
        </svg>
      ),
      title: "Team dashboard for supervisors",
      description: "See your crew's heat risk at a glance and step in before someone is in trouble."
    },
    {
      icon: (
        <svg viewBox="0 0 24 24" aria-hidden="true">
          <path d="M5 4h14v16H5zM9 8h6m-6 4h6m-6 4h3"/>
        </svg>
      ),
      title: "Works on low data",
      description: "Lightweight and offline-friendly, so alerts still reach you with a weak signal."
    }
  ];

  return (
    <section className="section features" id="features">
      <div className="container">
        <div className="section-heading">
          <p className="eyebrow">Features</p>
          <h2>Everything between a hot shift and a safe one</h2>
        </div>
        <div className="feature-grid">
          {features.map((feature, index) => (
            <article key={index} className="feature-card">
              <div className="feature-icon">{feature.icon}</div>
              <h3>{feature.title}</h3>
              <p>{feature.description}</p>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}

export default Features;
