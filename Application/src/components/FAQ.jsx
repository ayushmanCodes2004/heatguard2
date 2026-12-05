import { useState } from 'react';

function FAQ() {
  const [openIndex, setOpenIndex] = useState(null);

  const faqs = [
    {
      question: "Who is HeatGuard for?",
      answer: "HeatGuard is designed for people who work outside, including delivery riders, construction crews and traffic police, as well as the supervisors who support them."
    },
    {
      question: "How does it know the heat risk?",
      answer: "It combines local temperature and humidity to show a straightforward heat-risk reading for the worker's location."
    },
    {
      question: "Does it work with a weak signal?",
      answer: "HeatGuard is designed to use little data and keep core safety prompts available when coverage is limited."
    },
    {
      question: "Can supervisors see their team?",
      answer: "Yes. A team dashboard helps supervisors see heat risk across their crew and check in when someone may need support."
    },
    {
      question: "Is HeatGuard a medical service?",
      answer: "No. HeatGuard offers practical reminders and safety guidance. It does not diagnose, treat or replace medical care."
    },
    {
      question: "How do I get started?",
      answer: "Request a demo and tell us about your team. We will show you how HeatGuard can fit your outdoor shifts."
    }
  ];

  const toggleFAQ = (index) => {
    setOpenIndex(openIndex === index ? null : index);
  };

  return (
    <section className="section faq-section" id="faq">
      <div className="container split-grid">
        <div className="section-heading">
          <p className="eyebrow">FAQ</p>
          <h2>Questions, answered</h2>
        </div>
        <div className="faq-list">
          {faqs.map((faq, index) => (
            <div key={index} className="faq-item">
              <h3>
                <button 
                  type="button" 
                  aria-expanded={openIndex === index}
                  onClick={() => toggleFAQ(index)}
                >
                  {faq.question}
                  <svg viewBox="0 0 24 24" aria-hidden="true">
                    <path d="M5 12h14M12 5v14"/>
                  </svg>
                </button>
              </h3>
              <div className="faq-answer" hidden={openIndex !== index}>
                <p>{faq.answer}</p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

export default FAQ;
