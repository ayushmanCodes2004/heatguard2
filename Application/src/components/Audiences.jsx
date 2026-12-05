function Audiences() {
  const audiences = [
    {
      title: "Delivery riders",
      description: "Long hours on the road with little shade. Get alerts and cooling stops along your routes.",
      video: "/15295829_1280_720_24fps (1).mp4",
      alt: "Delivery riders",
      type: "video"
    },
    {
      title: "Construction workers",
      description: "Heavy work under open sky. Pace your breaks and water to the real heat risk on site.",
      video: "/14626383_720_1280_30fps.mp4",
      alt: "Construction workers",
      type: "video"
    },
    {
      title: "Traffic police",
      description: "Standing for hours on hot asphalt. Know when to rotate out and where to cool down.",
      video: "/19577833-hd_720_1280_30fps.mp4",
      alt: "Traffic police",
      type: "video"
    }
  ];

  return (
    <section className="section audiences" id="audiences">
      <div className="container">
        <div className="section-heading">
          <p className="eyebrow">Who it's for</p>
          <h2>Made for people who work in the sun</h2>
          <p>Different jobs, different heat. HeatGuard adapts its prompts to the role.</p>
        </div>
        <div className="audience-grid">
          {audiences.map((audience, index) => (
            <article key={index} className="audience-card">
              <div className="audience-photo">
                {audience.type === "video" ? (
                  <video 
                    src={audience.video} 
                    autoPlay 
                    muted 
                    loop 
                    playsInline
                    style={{ width: '100%', height: '100%', objectFit: 'cover' }}
                  />
                ) : (
                  <img src={audience.image} alt={audience.alt} />
                )}
              </div>
              <div className="audience-copy">
                <h3>{audience.title}</h3>
                <p>{audience.description}</p>
              </div>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}

export default Audiences;
