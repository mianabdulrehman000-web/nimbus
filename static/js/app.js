// Theme
(function(){
  const saved = localStorage.getItem("nimbus-theme");
  if (saved) document.documentElement.dataset.theme = saved;
  window.toggleTheme = function(){
    const cur = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = cur;
    localStorage.setItem("nimbus-theme", cur);
  };
})();
// Pricing toggle
function setBilling(yearly){
  document.querySelectorAll("[data-monthly]").forEach(el=>{
    el.textContent = yearly ? el.dataset.yearly : el.dataset.monthly;
  });
  document.querySelectorAll(".bill-period").forEach(el=> el.textContent = yearly ? "/year" : "/month");
  const sw = document.getElementById("billSwitch"); if (sw) sw.classList.toggle("on", yearly);
}
// Copy link
function copyText(id, btn){
  const el = document.getElementById(id);
  el.select(); el.setSelectionRange(0, 99999);
  navigator.clipboard.writeText(el.value).then(()=>{ if(btn){ const t=btn.textContent; btn.textContent="Copied ✓"; setTimeout(()=>btn.textContent=t,1500);} });
}
// Upload with progress + cancel
document.addEventListener("DOMContentLoaded", function(){
  const dz = document.getElementById("dropzone");
  if (!dz) return;
  const input = document.getElementById("fileInput");
  const list = document.getElementById("uploadList");
  const folderSel = document.getElementById("uploadFolder");
  dz.addEventListener("click", ()=> input.click());
  ["dragover","dragenter"].forEach(e=> dz.addEventListener(e, ev=>{ ev.preventDefault(); dz.classList.add("drag"); }));
  ["dragleave","drop"].forEach(e=> dz.addEventListener(e, ev=>{ ev.preventDefault(); dz.classList.remove("drag"); }));
  dz.addEventListener("drop", ev=> uploadFiles(ev.dataTransfer.files));
  input.addEventListener("change", ()=> uploadFiles(input.files));
  function csrf(){ return document.querySelector("[name=csrfmiddlewaretoken]").value; }
  function uploadFiles(files){
    [...files].forEach(file=>{
      const row = document.createElement("div"); row.className = "upload-item";
      row.innerHTML = `<span>⬆️ ${file.name}</span>`;
      const bar = document.createElement("div"); bar.className = "progress";
      const fill = document.createElement("div"); bar.appendChild(fill); row.appendChild(bar);
      const status = document.createElement("span"); status.textContent = "0%"; row.appendChild(status);
      const cancel = document.createElement("button"); cancel.className = "btn btn-sm"; cancel.textContent = "Cancel"; row.appendChild(cancel);
      list.appendChild(row);
      const fd = new FormData(); fd.append("files", file);
      if (folderSel && folderSel.value) fd.append("folder", folderSel.value);
      const xhr = new XMLHttpRequest();
      xhr.open("POST", dz.dataset.url);
      xhr.setRequestHeader("X-CSRFToken", csrf());
      xhr.setRequestHeader("X-Requested-With", "XMLHttpRequest");
      cancel.onclick = ()=>{ xhr.abort(); status.textContent = "Cancelled"; fill.style.background = "#dc2626"; };
      xhr.upload.onprogress = e=>{ if (e.lengthComputable){ const p = Math.round(e.loaded*100/e.total); fill.style.width = p+"%"; status.textContent = p+"%"; } };
      xhr.onload = ()=>{
        try {
          const data = JSON.parse(xhr.responseText);
          const r = data.results[0];
          if (r.ok){ status.textContent = "Done ✓"; setTimeout(()=> location.reload(), 700); }
          else { status.textContent = "Error: " + r.error; fill.style.background = "#dc2626"; }
        } catch(e){ status.textContent = "Error"; }
      };
      xhr.onerror = ()=>{ status.textContent = "Network error"; };
      xhr.send(fd);
    });
  }
});
