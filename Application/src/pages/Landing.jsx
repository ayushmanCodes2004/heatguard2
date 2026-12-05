import Hero from '../components/Hero';
import Audiences from '../components/Audiences';
import Features from '../components/Features';
import HowItWorks from '../components/HowItWorks';
import FieldValues from '../components/FieldValues';
import DemoBanner from '../components/DemoBanner';
import FAQ from '../components/FAQ';
import Contact from '../components/Contact';

function Landing({ onGetStarted }) {
  return (
    <main>
      <Hero onGetStarted={onGetStarted} />
      <Audiences />
      <Features />
      <HowItWorks />
      <FieldValues />
      <DemoBanner onGetStarted={onGetStarted} />
      <FAQ />
      <Contact />
    </main>
  );
}

export default Landing;
