function DemoBanner({ onGetStarted }) {
  return (
    <section className="demo-banner">
      <img 
        src="https://images.unsplash.com/photo-1773588479970-4dbe0959a908?crop=entropy&cs=tinysrgb&fit=max&fm=jpg&ixlib=rb-4.1.0&q=80&w=1080" 
        alt="" 
        aria-hidden="true"
      />
      <div className="container demo-banner-inner">
        <div>
          <h2>See HeatGuard with your crew in mind.</h2>
          <p>Tell us how your team works outside and we will show you how the alerts would fit.</p>
        </div>
        <button className="button button-dark" type="button" onClick={onGetStarted}>
          Create your account
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M5 12h14m-6-6 6 6-6 6"/>
          </svg>
        </button>
      </div>
    </section>
  );
}

export default DemoBanner;
