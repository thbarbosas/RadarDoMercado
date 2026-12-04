jq -c '.data.alexandria[].data as $d | $d.complaints[] | {tab:$d.status,c:.company_name,t:((.title+" "+(.description//""))|ascii_downcase),s:.status,so:.solved,e:.evaluated,sc:.score,d:.deal_again,dt:.created[0:10]}' response.json > rows.jsonl
awk '
function g(k,  r){ if(match($0,"\"" k "\":[^,}]*")){r=substr($0,RSTART+length(k)+3,RLENGTH-length(k)-3); gsub(/"/,"",r); return r} return ""}
{l=tolower($0); s="ni";
 if(l~/fazenda|s.tio |ch.cara|granja|avi.rio|secador|secagem|gr.os|agroneg|agr.cola|rural|estufa|suinoc|lavoura|produtor rural|pecu.ri|irriga/) s="agro";
 else if(l~/ind.stria|industrial|f.brica|caldeira|empilhadeira|metal.rg|galp.o/) s="ind";
 else if(l~/restaurante|padaria|lanchonete|pizzaria|hotel|pousada|com.rcio|estabelecimento|meu neg.cio|nosso neg.cio|academia|lavanderia|cl.nica|escola|hospital|supermercado|mercadinho|pastelaria|confeitaria|buffet|minha empresa|nossa empresa|empresa cliente|sou revendedor|minha revenda|nossa revenda|ser revendedor|revendedor de g|pra.a de alimenta|delivery/) s="com";
 else if(l~/botij|p13|p-13|p 13|vale g.s|vale-g.s|entregador|disk g.s|registro do g/) s="p13";
 else if(l~/condom.nio|apartamento|apto|pr.dio|morador|s.ndic|minha casa|resid.ncia|kitnet/) s="res";
 else if(l~/cnpj/) s="com";
 else if(l~/minha m.e|fog.o|aquecedor|chuveiro|unidade|moro |im.vel|casa|cozinha/) s="res";
 c=g("c"); sub(/ .*/,"",c); k=c" "s" "g("tab");
 n[k]++; if(g("s")=="ANSWERED")a[k]++;
 if(g("e")=="true"){e[k]++; v=g("sc"); if(v!="null"){sc[k]+=v; ns[k]++} if(g("so")=="true")so[k]++; if(g("d")=="true")d[k]++}
 if(l~/cobran|fatura|boleto|valor|pre.o|multa|reajuste|aumento/)th[k" cobr"]++;
 if(l~/demora|religa|visita|instala|agend|prazo|t.cnico/)th[k" exec"]++;
 if(l~/sem g.s|abastec|entrega|n.o recebi|falta de g/)th[k" abast"]++;
 if(l~/vaza|seguran|cheiro de g/)th[k" seg"]++;
 if(l~/cancel|contrato|titularidade|fidelidade|rescis/)th[k" contr"]++;
 if(l~/medidor|leitura|consumo/)th[k" med"]++;
}
END{for(k in n){printf "%s n=%d r=%d e=%d ns=%d sc=%d so=%d d=%d |",k,n[k],a[k],e[k],ns[k],sc[k],so[k],d[k]; split("cobr exec abast seg contr med",T," "); for(i=1;i<=6;i++)printf " %s=%d",T[i],th[k" "T[i]]; print ""}}' rows.jsonl | sort
