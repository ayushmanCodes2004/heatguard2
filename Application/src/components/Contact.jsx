import { useState } from 'react';

function Contact() {
  const [formData, setFormData] = useState({
    name: '',
    email: '',
    phone: '',
    topic: 'Request a demo',
    message: ''
  });
  const [formStatus, setFormStatus] = useState('');
  const [isValid, setIsValid] = useState(false);

  const handleChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: value
    }));
    
    // Simple validation check
    const newFormData = { ...formData, [name]: value };
    const valid = newFormData.name && newFormData.email && newFormData.message;
    setIsValid(valid);
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (!isValid) return;
    
    setFormStatus("This demo form isn't connected to a submission service yet.");
  };

  return (
    <section className="section contact-section" id="contact">
      <div className="container split-grid">
        <div className="section-heading">
          <p className="eyebrow">Contact</p>
          <h2>Request a demo</h2>
          <p>Share a few details and we will get back to you about HeatGuard for your team.</p>
        </div>
        <form className="contact-form" onSubmit={handleSubmit}>
          <div className="form-row">
            <label>
              Your name
              <input 
                name="name" 
                autoComplete="name" 
                required 
                value={formData.name}
                onChange={handleChange}
              />
            </label>
            <label>
              Email
              <input 
                name="email" 
                type="email" 
                autoComplete="email" 
                required 
                value={formData.email}
                onChange={handleChange}
              />
            </label>
          </div>
          <div className="form-row">
            <label>
              Phone (optional)
              <input 
                name="phone" 
                type="tel" 
                autoComplete="tel"
                value={formData.phone}
                onChange={handleChange}
              />
            </label>
            <label>
              What is this about?
              <select 
                name="topic"
                value={formData.topic}
                onChange={handleChange}
              >
                <option>Request a demo</option>
                <option>Team or company plan</option>
                <option>Press</option>
                <option>Something else</option>
              </select>
            </label>
          </div>
          <label>
            Message
            <textarea 
              name="message" 
              rows="4" 
              required
              value={formData.message}
              onChange={handleChange}
            />
          </label>
          <button 
            className="button button-primary submit-button" 
            type="submit" 
            disabled={!isValid}
          >
            Send message
          </button>
          <p className="form-status" role="status" aria-live="polite">
            {formStatus}
          </p>
        </form>
      </div>
    </section>
  );
}

export default Contact;
