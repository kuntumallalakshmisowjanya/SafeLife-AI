import { ExternalLink, MapPin, Phone, Star } from "lucide-react";
import { useState } from "react";
import api from "../services/api.js";
import { useLocation } from "../hooks/useLocation.js";

export default function HospitalFinder() {
  const { location, error, requestLocation } = useLocation();
  const [hospitals, setHospitals] = useState([]);
  const [selectedHospital, setSelectedHospital] = useState(null);
  const [status, setStatus] = useState("");
  const [isSearching, setIsSearching] = useState(false);
  const [expandedPlaceId, setExpandedPlaceId] = useState("");
  const [detailsByPlaceId, setDetailsByPlaceId] = useState({});
  const [detailsErrors, setDetailsErrors] = useState({});
  const [loadingPlaceId, setLoadingPlaceId] = useState("");
  const mapCoordinates = selectedHospital
    ? `${selectedHospital.latitude},${selectedHospital.longitude}`
    : location
      ? `${location.latitude},${location.longitude}`
      : "";
  const mapLabel = selectedHospital?.name || "Hospitals near your location";
  const mapSearchUrl = mapCoordinates
    ? `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(`hospitals near ${mapCoordinates}`)}`
    : "";

  async function search() {
    if (!location) {
      setStatus("Location permission is required to search nearby hospitals.");
      return;
    }

    setIsSearching(true);
    setStatus("");
    try {
      const response = await api.get("/hospitals/nearby", {
        params: {
          latitude: location.latitude,
          longitude: location.longitude,
        },
      });
      setHospitals(response.data.hospitals);
      setSelectedHospital(response.data.hospitals.find((hospital) => hospital.latitude != null && hospital.longitude != null) || null);
      setDetailsByPlaceId({});
      setDetailsErrors({});
      setExpandedPlaceId("");
      setStatus(
        response.data.hospitals.length
          ? "Nearby hospitals found."
          : "No nearby hospital records returned.",
      );
    } catch (requestError) {
      setStatus(requestError.response?.data?.detail || "Hospital search unavailable.");
    } finally {
      setIsSearching(false);
    }
  }

  async function toggleDetails(hospital) {
    const placeId = hospital.place_id;
    if (expandedPlaceId === placeId) {
      setExpandedPlaceId("");
      return;
    }

    setExpandedPlaceId(placeId);
    setDetailsErrors((current) => ({ ...current, [placeId]: "" }));
    if (detailsByPlaceId[placeId]) return;

    setLoadingPlaceId(placeId);
    try {
      const response = await api.get(`/hospitals/${encodeURIComponent(placeId)}`);
      setDetailsByPlaceId((current) => ({ ...current, [placeId]: response.data }));
    } catch (requestError) {
      setDetailsErrors((current) => ({
        ...current,
        [placeId]: requestError.response?.data?.detail || "Hospital details unavailable.",
      }));
    } finally {
      setLoadingPlaceId("");
    }
  }

  return (
    <main className="page-shell">
      <div className="page-heading">
        <span>Medical assistance</span>
        <h1>Nearby hospital finder</h1>
        <p>Find nearby hospitals, view the map and details, and open driving directions.</p>
      </div>
      <div className="form-actions">
        <button className="primary-button" onClick={requestLocation} type="button">
          <MapPin /> Use my location
        </button>
        <button
          className="secondary-button"
          disabled={isSearching}
          onClick={search}
          type="button"
        >
          {isSearching ? "Searching..." : "Search hospitals"}
        </button>
      </div>
      {status && <div className="form-status" role="status">{status}</div>}
      {error && <div className="form-status" role="alert">{error}</div>}
      {hospitals.length ? (
        <div className="dashboard-grid hospital-grid">
          {hospitals.map((hospital) => {
            const placeId = hospital.place_id;
            const details = detailsByPlaceId[placeId];
            const isExpanded = expandedPlaceId === placeId;
            const hospitalCoordinates = `${hospital.latitude},${hospital.longitude}`;
            const directionsUrl = `https://www.google.com/maps/dir/?api=1&${location ? `origin=${location.latitude},${location.longitude}&` : ""}destination=${encodeURIComponent(hospitalCoordinates)}&destination_place_id=${encodeURIComponent(placeId)}&travelmode=driving`;
            const placeUrl = `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(`${hospital.name} ${hospital.address || ""}`)}&query_place_id=${encodeURIComponent(placeId)}`;

            return (
              <article className="category-card hospital-card" key={placeId}>
                <div>
                  <h3>{hospital.name}</h3>
                  <p>{hospital.address || "Address unavailable"}</p>
                  <div className="hospital-meta">
                    {hospital.rating != null && <span>Rating: {hospital.rating}</span>}
                    {hospital.user_ratings_total != null && <span>{hospital.user_ratings_total} reviews</span>}
                    {hospital.open_now != null && (
                      <span>{hospital.open_now ? "Open now" : "Currently closed"}</span>
                    )}
                    {hospital.business_status && hospital.business_status !== "OPERATIONAL" && (
                      <span>{hospital.business_status.replaceAll("_", " ").toLowerCase()}</span>
                    )}
                  </div>
                </div>
                <div className="hospital-actions">
                  <button
                    className="secondary-button"
                    onClick={() => setSelectedHospital(hospital)}
                    type="button"
                    disabled={hospital.latitude == null || hospital.longitude == null}
                    aria-pressed={selectedHospital?.place_id === placeId}
                  >
                    <MapPin size={16} /> Show on map
                  </button>
                  <button
                    className="secondary-button"
                    disabled={!placeId || loadingPlaceId === placeId}
                    onClick={() => toggleDetails(hospital)}
                    type="button"
                    aria-expanded={isExpanded}
                    aria-controls={`hospital-details-${placeId}`}
                  >
                    {loadingPlaceId === placeId
                      ? "Loading details..."
                      : isExpanded
                        ? "Hide details"
                        : "View phone & details"}
                  </button>
                  <a
                    className="secondary-button"
                    href={placeUrl}
                    target="_blank"
                    rel="noreferrer"
                  >
                    Open in Google Maps <ExternalLink size={16} />
                  </a>
                  <a
                    className="secondary-button"
                    href={directionsUrl}
                    target="_blank"
                    rel="noreferrer"
                  >
                    Directions <ExternalLink size={16} />
                  </a>
                </div>
                {isExpanded && (
                  <div
                    className="hospital-details"
                    id={`hospital-details-${placeId}`}
                    aria-live="polite"
                  >
                    {detailsErrors[placeId] && (
                      <p className="hospital-detail-error" role="alert">
                        {detailsErrors[placeId]}
                      </p>
                    )}
                    {details && (
                      <>
                        {details.formatted_address && <p>{details.formatted_address}</p>}
                        <p>
                          {details.formatted_phone_number ? (
                            <a
                              href={`tel:${details.formatted_phone_number}`}
                              aria-label={`Call ${details.name || hospital.name} at ${details.formatted_phone_number}`}
                            >
                              <Phone size={16} /> {details.formatted_phone_number}
                            </a>
                          ) : (
                            "Google Maps has no public phone number for this listing."
                          )}
                        </p>
                        {details.website && (
                          <a href={details.website} target="_blank" rel="noreferrer">
                            Website <ExternalLink size={16} />
                          </a>
                        )}
                        {details.rating != null && (
                          <p className="hospital-rating">
                            <Star size={16} /> {details.rating}
                            {details.user_ratings_total != null && ` · ${details.user_ratings_total} reviews`}
                          </p>
                        )}
                        {details.business_status && (
                          <p>Status: {details.business_status.replaceAll("_", " ").toLowerCase()}</p>
                        )}
                        {details.opening_hours?.open_now != null && (
                          <p>
                            {details.opening_hours.open_now
                              ? "Open now"
                              : "Currently closed"}
                          </p>
                        )}
                        {details.opening_hours?.weekday_text?.length > 0 && (
                          <ul className="hospital-hours">
                            {details.opening_hours.weekday_text.map((hours) => (
                              <li key={hours}>{hours}</li>
                            ))}
                          </ul>
                        )}
                      </>
                    )}
                  </div>
                )}
              </article>
            );
          })}
        </div>
      ) : (
        <div className="map-placeholder">
          <MapPin />
          <strong>Share your location to display a map</strong>
          <p>Allow location access to show this area on Google Maps and search nearby hospitals.</p>
        </div>
      )}
      {mapCoordinates && (
        <section className="hospital-map-section" aria-label="Google map of selected hospital">
          <div className="hospital-map-heading">
            <div>
              <span className="eyebrow">Google Maps</span>
              <h2>{mapLabel}</h2>
              <p>{selectedHospital?.address || "Showing the location shared by your browser."}</p>
            </div>
            <a
              className="secondary-button"
              href={selectedHospital
                ? `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(`${selectedHospital.name} ${selectedHospital.address || ""}`)}&query_place_id=${encodeURIComponent(selectedHospital.place_id)}`
                : mapSearchUrl}
              target="_blank"
              rel="noreferrer"
            >
              {selectedHospital ? "Open full map" : "Search hospitals on Google Maps"} <ExternalLink size={16} />
            </a>
          </div>
          <iframe
            className="hospital-map-frame"
            title={`Google Map showing ${mapLabel}`}
            src={`https://www.google.com/maps?q=${encodeURIComponent(mapCoordinates)}&z=15&output=embed`}
            loading="lazy"
            referrerPolicy="no-referrer-when-downgrade"
            allowFullScreen
          />
        </section>
      )}
    </main>
  );
}
