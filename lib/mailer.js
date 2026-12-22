// Optional SMTP mailer for inquiry notifications and auto-reply quotations.
// If SMTP is not configured in admin settings, mail sending is skipped gracefully.
const nodemailer = require('nodemailer');

function getTransporter(settings) {
  if (!settings || !settings.smtp_host || !settings.smtp_user || !settings.smtp_pass) return null;
  const secure = settings.smtp_secure !== '0';
  return nodemailer.createTransport({
    host: settings.smtp_host,
    port: parseInt(settings.smtp_port || '465', 10),
    secure,
    auth: { user: settings.smtp_user, pass: settings.smtp_pass }
  });
}

const TYPE_LABEL = {
  sample: 'SAMPLE REQUEST',
  order: 'ORDER LIST',
  chat: 'LIVE CHAT MESSAGE',
  inquiry: 'INQUIRY'
};

// 多款清单在邮件里也要能一眼看清，否则销售还得回后台对数量
function itemsTable(inquiry) {
  const items = Array.isArray(inquiry.items) ? inquiry.items : [];
  if (!items.length) return '';
  const rows = items.map(it => `
    <tr>
      <td style="padding:6px 10px;border-bottom:1px solid #eee;">${it.model}</td>
      <td style="padding:6px 10px;border-bottom:1px solid #eee;">${it.name || ''}</td>
      <td style="padding:6px 10px;border-bottom:1px solid #eee;">${it.color || '—'}</td>
      <td style="padding:6px 10px;border-bottom:1px solid #eee;text-align:right;">${it.qty}</td>
      <td style="padding:6px 10px;border-bottom:1px solid #eee;text-align:right;">¥${it.unit}</td>
      <td style="padding:6px 10px;border-bottom:1px solid #eee;text-align:right;">¥${it.amount}</td>
    </tr>`).join('');
  return `
    <table style="border-collapse:collapse;margin:10px 0;font-size:13px;">
      <tr style="background:#f6f6f6;">
        <th style="padding:6px 10px;text-align:left;">Model</th>
        <th style="padding:6px 10px;text-align:left;">Name</th>
        <th style="padding:6px 10px;text-align:left;">Color</th>
        <th style="padding:6px 10px;text-align:right;">Qty</th>
        <th style="padding:6px 10px;text-align:right;">Unit</th>
        <th style="padding:6px 10px;text-align:right;">Amount</th>
      </tr>${rows}
      <tr>
        <td colspan="3" style="padding:8px 10px;font-weight:bold;">Total</td>
        <td style="padding:8px 10px;text-align:right;font-weight:bold;">${inquiry.total_qty || ''}</td>
        <td></td>
        <td style="padding:8px 10px;text-align:right;font-weight:bold;">¥${inquiry.total_cny || ''}</td>
      </tr>
    </table>`;
}

async function sendInquiryEmails(settings, inquiry) {
  const transporter = getTransporter(settings);
  if (!transporter) return { sent: false, reason: 'SMTP not configured' };
  const from = settings.smtp_from || settings.smtp_user;
  const typeLabel = TYPE_LABEL[inquiry.type] || TYPE_LABEL.inquiry;
  const productLine = inquiry.product_model ? `Product: ${inquiry.product_model} (${inquiry.product_name || ''})\n` : '';
  const qtyLine = inquiry.quantity ? `Quantity: ${inquiry.quantity}\n` : '';
  const leadLine = inquiry.lead_type && inquiry.lead_type !== 'general' ? `Inquiry type: ${String(inquiry.lead_type).toUpperCase()}\n` : '';
  const sourceLine = inquiry.source ? `Source page: ${inquiry.source}\n` : '';
  const attachLine = inquiry.attachment ? `Attachment: ${inquiry.attachment_name || inquiry.attachment} (${settings.site_url || ''}${inquiry.attachment})\n` : '';
  const quoteUrl = inquiry.ref
    ? String(settings.site_url || 'https://www.joefoxwatch.com').replace(/\/$/, '') + '/quotation/' + inquiry.ref
    : '';
  const quoteLine = quoteUrl
    ? `<p style="margin:14px 0;"><a href="${quoteUrl}" style="background:#111;color:#fff;padding:10px 22px;border-radius:6px;text-decoration:none;">Open quotation ${inquiry.ref}</a></p>`
    : '';
  const adminHtml = `
    <h2>New ${typeLabel} from website</h2>
    <p><b>Name:</b> ${inquiry.name}<br/>
    <b>Company:</b> ${inquiry.company || '-'}<br/>
    <b>Country:</b> ${inquiry.country || '-'}<br/>
    <b>Email:</b> ${inquiry.email || '-'}<br/>
    <b>Phone/WhatsApp:</b> ${inquiry.phone || '-'}<br/>
    ${leadLine}${sourceLine}${productLine}${qtyLine}${attachLine}
    <b>Message:</b><br/>${(inquiry.message || '-').replace(/\n/g, '<br/>')}</p>
    ${itemsTable(inquiry)}
    ${quoteLine}`;
  const customerHtml = `
    <p>Dear ${inquiry.name},</p>
    <p>Thank you for contacting JOEFOX Watch Factory. We have received your ${typeLabel.toLowerCase()}${inquiry.product_model ? ` for model <b>${inquiry.product_model}</b>` : ''} and will send you a quotation shortly (usually within 24 hours).</p>
    ${quoteUrl ? `<p>You can view and print the quotation at any time:<br/><a href="${quoteUrl}">${quoteUrl}</a></p>` : ''}
    <p>If you need an urgent reply, reach us directly on WhatsApp: ${settings.whatsapp}.</p>
    <p>Best regards,<br/>JOEFOX Watch Co., Ltd.<br/>${settings.email}</p>`;
  try {
    await transporter.sendMail({
      from, to: settings.email,
      subject: `[JOEFOX] New ${typeLabel}: ${inquiry.name}${inquiry.product_model ? ' - ' + inquiry.product_model : ''}`,
      html: adminHtml
    });
    // 买家只留了 WhatsApp 的时候跳过回执，不要让整封信失败
    if (inquiry.email) {
      await transporter.sendMail({
        from, to: inquiry.email,
        subject: 'We received your inquiry - JOEFOX Watch Factory',
        html: customerHtml
      });
    }
    return { sent: true };
  } catch (err) {
    console.error('Mail sending failed:', err.message);
    return { sent: false, reason: err.message };
  }
}

module.exports = { sendInquiryEmails, getTransporter };
