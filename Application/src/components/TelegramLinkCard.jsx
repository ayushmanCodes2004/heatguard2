import { useCallback, useEffect, useState } from 'react';
import { heatGuardApi } from '../utils/api';

function TelegramLinkCard({
  accessToken,
  alertStatus,
  alertError,
  onRetryAlert,
  onLinkedChange
}) {
  const [linked, setLinked] = useState(false);
  const [botLink, setBotLink] = useState('');
  const [linkExpiresAt, setLinkExpiresAt] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const updateLinkStatus = useCallback(async (signal) => {
    const result = await heatGuardApi.getTelegramStatus({
      signal,
      headers: { Authorization: `Bearer ${accessToken}` }
    });
    if (typeof result?.linked !== 'boolean') {
      throw new Error('Telegram connection status returned an invalid response.');
    }
    setLinked(result.linked);
    onLinkedChange(result.linked);
    setError('');
  }, [accessToken, onLinkedChange]);

  useEffect(() => {
    if (!accessToken) return undefined;
    const controller = new AbortController();
    updateLinkStatus(controller.signal).catch((statusError) => {
      if (statusError.name !== 'AbortError') setError(statusError.message);
    });
    return () => controller.abort();
  }, [accessToken, updateLinkStatus]);

  useEffect(() => {
    if (!botLink || !linkExpiresAt || linked || !accessToken) return undefined;
    const controller = new AbortController();
    const intervalId = window.setInterval(() => {
      if (Date.now() >= linkExpiresAt) {
        setBotLink('');
        setLinkExpiresAt(0);
        setError('Telegram link expired. Create a fresh link to connect.');
        return;
      }
      updateLinkStatus(controller.signal).catch((statusError) => {
        if (statusError.name !== 'AbortError') setError(statusError.message);
      });
    }, 3000);
    return () => {
      window.clearInterval(intervalId);
      controller.abort();
    };
  }, [accessToken, botLink, linkExpiresAt, linked, updateLinkStatus]);

  const handleConnect = async () => {
    setBusy(true);
    setError('');
    setBotLink('');
    setLinkExpiresAt(0);
    try {
      const result = await heatGuardApi.createTelegramLink({
        headers: { Authorization: `Bearer ${accessToken}` }
      });
      let botUrl;
      try {
        botUrl = new URL(result?.botLink);
      } catch {
        throw new Error('Telegram link creation returned an invalid URL.');
      }
      if (botUrl.protocol !== 'https:' || botUrl.hostname !== 't.me') {
        throw new Error('Telegram link creation returned an invalid URL.');
      }
      if (!Number.isFinite(result?.expiresInSeconds) || result.expiresInSeconds <= 0) {
        throw new Error('Telegram link creation returned an invalid expiry.');
      }
      setBotLink(botUrl.toString());
      setLinkExpiresAt(Date.now() + result.expiresInSeconds * 1000);
    } catch (linkError) {
      setError(linkError.message);
    } finally {
      setBusy(false);
    }
  };

  const handleDisconnect = async () => {
    setBusy(true);
    setError('');
    try {
      await heatGuardApi.unlinkTelegram({
        headers: { Authorization: `Bearer ${accessToken}` }
      });
      setLinked(false);
      setBotLink('');
      setLinkExpiresAt(0);
      onLinkedChange(false);
    } catch (unlinkError) {
      setError(unlinkError.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="telegram-card" aria-labelledby="telegram-heading">
      <div className="telegram-card-copy">
        <h2 id="telegram-heading">Get HIGH and EXTREME alerts on Telegram</h2>
        <p>
          Connect your Telegram account to receive heat alerts and a nearby water
          and cooling-place map link. Telegram needs you to start the HeatGuard bot;
          your phone number alone cannot receive bot messages.
        </p>
        <p className="telegram-privacy-note">
          Alerts include your current coordinates so the map link can
          find nearby places. You can disconnect at any time.
        </p>
      </div>
      <div className="telegram-card-actions">
        {linked ? (
          <>
            <span className="telegram-linked" role="status">Telegram connected</span>
            <button type="button" className="telegram-button telegram-button-secondary" onClick={handleDisconnect} disabled={busy}>
              {busy ? 'Disconnecting…' : 'Disconnect'}
            </button>
          </>
        ) : (
          <button type="button" className="telegram-button" onClick={handleConnect} disabled={busy}>
            {busy ? 'Preparing link…' : 'Connect Telegram'}
          </button>
        )}
        {botLink && !linked && (
          <>
            <a className="telegram-open-link" href={botLink} target="_blank" rel="noreferrer">
              Open HeatGuard bot and tap Start
            </a>
            <span className="telegram-link-expiry">Link expires after 10 minutes.</span>
          </>
        )}
      </div>
      {error && <p className="telegram-message telegram-error" role="alert">{error}</p>}
      {alertStatus === 'sending' && (
        <p className="telegram-message" role="status">Sending your heat alert to Telegram…</p>
      )}
      {alertStatus === 'sent' && (
        <p className="telegram-message" role="status">Heat alert sent to Telegram.</p>
      )}
      {alertStatus === 'not-linked' && (
        <p className="telegram-message" role="status">Connect your Telegram account to receive this alert.</p>
      )}
      {alertError && (
        <p className="telegram-message telegram-error" role="alert">
          {alertError}{' '}
          <button className="telegram-retry" type="button" onClick={onRetryAlert}>Retry alert</button>
        </p>
      )}
    </section>
  );
}

export default TelegramLinkCard;
