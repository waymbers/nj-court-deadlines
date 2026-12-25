async (urls) => {
  const origin = "https://www.njcourts.gov";
  if (location.origin !== origin || urls.some(url => new URL(url).origin !== origin))
    return alert("Open the public NJ Courts rules page first.");
  const batch = {};
  for (const url of urls) {
    try {
      const response = await fetch(url, {
        redirect: "error", mode: "same-origin", signal: AbortSignal.timeout(30000)
      });
      if (response.status !== 200) throw Error("HTTP " + response.status);
      const blob = await response.blob();
      if (blob.size > 20000000) throw Error("Oversize");
      const encoded = await new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result.split(",")[1]);
        reader.onerror = reject;
        reader.readAsDataURL(blob);
      });
      batch[url] = {encoded, mime: blob.type.split(";")[0], time: new Date().toISOString()};
    } catch (error) {
      batch[url] = {error: String(error)};
      if (/HTTP (403|429)/.test(String(error))) break;
    }
    await new Promise(resolve => setTimeout(resolve, 1000));
  }
  const link = document.createElement("a");
  link.href = URL.createObjectURL(new Blob([JSON.stringify(batch)], {type:"application/json"}));
  link.download = "nj-batch.json";
  link.click();
  setTimeout(() => URL.revokeObjectURL(link.href), 60000);
}
